"""Pinned ChatGPT-login Codex app-server transport with host-executed file tools.

The isolated profile controls configuration and instructions. File callbacks enforce
host path confinement; the effective provider tool inventory still needs live proof.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import selectors
import signal
import subprocess
import sys
import tempfile
import time
from collections import deque
from contextlib import contextmanager
from pathlib import Path

from codex_files import TOOL_DEFINITIONS

CLI_VERSION = "0.177.1"
CATALOG = Path(__file__).with_name("codex_models.json")
_FEATURES = dict.fromkeys((
    "shell_tool", "unified_exec", "code_mode", "code_mode_only", "apps", "plugins",
    "multi_agent", "multi_agent_v2", "hooks", "memories", "image_generation", "view_image",
    "standalone_web_search", "browser_use", "computer_use", "context_management",
    "current_time_reminder", "sleep_tool", "deferred_executor", "enable_fanout", "goals",
    "request_permissions_tool", "token_budget", "tool_suggest", "send_message_to_user_async",
    "config_tools", "mcp_connection_sharing",
), False)
_FEATURES["skip_host_skill_discovery"] = True
_POLICY = {
    "model_provider": "openai", "forced_login_method": "chatgpt",
    "cli_auth_credentials_store": "file", "approval_policy": "never", "sandbox_mode": "read-only",
    "project_doc_max_bytes": 0, "web_search": "disabled", "mcp_servers": {},
    "features": _FEATURES, "cloud": {"skills": {"enabled": False}},
    "skills": {"include_instructions": False, "bundled": {"enabled": False}},
    "tools": {"update_plan": {"enabled": False}, "experimental_request_user_input": {"enabled": False}},
}
_OVERRIDES = {
    "CODEX_API_KEY", "CODEX_ACCESS_TOKEN", "CODEX_AUTH_TOKEN", "CODEX_BASE_URL", "CODEX_MODEL_PROVIDER",
    "CODEX_PROVIDER", "CODEX_REMOTE", "CODEX_REMOTE_URL", "CODEX_CLOUD_TASK_ID", "CHATGPT_BASE_URL",
    "CHATGPT_ACCESS_TOKEN",
}
_SECRET_KEYS = {"accesstoken", "refreshtoken", "idtoken", "apikey", "authorization", "auth", "tokens"}
_PASSIVE_NOTIFICATIONS = {
    "thread/started", "thread/status/changed", "thread/readState/changed", "turn/started",
    "item/agentMessage/delta", "item/reasoning/summaryTextDelta", "item/reasoning/summaryPartAdded",
    "item/reasoning/textDelta", "account/rateLimits/updated", "turn/moderationMetadata",
    "model/safetyBuffering/updated", "model/verification", "modelProvider/authRecoveryStarted",
    "modelProvider/authRecoveryCompleted", "serverRequest/resolved",
    "configWarning", "warning",
}


class CodexError(RuntimeError):
    """No complete measurement was produced; ``reason`` is caller-mappable."""

    def __init__(self, message: str, reason: str = "transport_error"):
        super().__init__(message)
        self.reason = reason
        self.evidence = {}


def _safe(value):
    if isinstance(value, dict):
        return {key: "[REDACTED]" if re.sub(r"[^a-z]", "", key.lower()) in _SECRET_KEYS else _safe(item)
                for key, item in value.items()}
    if isinstance(value, list):
        return [_safe(item) for item in value]
    if isinstance(value, str):
        value = re.sub(r"(?i)\bBearer\s+\S+", "Bearer [REDACTED]", value)
        return re.sub(r"\b(?:sk-[A-Za-z0-9_-]+|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)",
                      "[REDACTED]", value)
    return value


def _environment(profile: Path, *, validate: bool = True) -> dict:
    if validate and any(value and (key in _OVERRIDES or key.startswith(("OPENAI_", "AZURE_OPENAI_")))
                        for key, value in os.environ.items()):
        raise CodexError("Remove inherited API/provider/base-URL overrides for ChatGPT login.", "configuration_error")
    keys = ("HOME", "USER", "LOGNAME", "PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "TMPDIR", "TMP", "TEMP")
    return {**{key: os.environ[key] for key in keys if key in os.environ}, "CODEX_HOME": str(profile)}


def _flatten(mapping, prefix=""):
    for key, value in mapping.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict) and value:
            yield from _flatten(value, path)
        else:
            yield path, value


def _toml(value):
    return "{}" if value == {} else json.dumps(value, ensure_ascii=True)


def _settings(model: str, effort: str) -> dict:
    try:
        catalog = json.loads(CATALOG.read_text())
        selected = next(entry for entry in catalog["models"] if entry["slug"] == model)
        efforts = {entry["effort"] for entry in selected["supported_reasoning_levels"]}
    except (OSError, ValueError, KeyError, StopIteration, TypeError) as error:
        raise CodexError("Model is absent from the frozen Codex catalog.", "configuration_error") from error
    if effort not in efforts:
        raise CodexError("Reasoning effort is absent from the frozen Codex catalog.", "configuration_error")
    return {**_POLICY, "model": model, "model_reasoning_effort": effort, "model_catalog_json": str(CATALOG.resolve())}


@contextmanager
def _profile(settings, *, auth):
    with tempfile.TemporaryDirectory(prefix="causal-codex-") as directory:
        profile = Path(directory)
        profile.chmod(0o700)
        env = _environment(profile, validate=auth)
        if auth:
            original = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).expanduser().resolve()
            if not (original / "auth.json").is_file():
                raise CodexError("A file-backed Codex ChatGPT login is required; run codex login.", "configuration_error")
            (profile / "auth.json").symlink_to(original / "auth.json")
            (profile / "auth.lock").symlink_to(original / "auth.lock")
        (profile / "config.toml").write_text("\n".join(f"{key} = {_toml(value)}" for key, value in _flatten(settings)) + "\n")
        yield profile, env


def _command(args, env, cwd, deadline):
    from scorer import _terminate_group

    proc = session = None
    try:
        proc = subprocess.Popen(args, env=env, cwd=cwd, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        session = _Session(proc, deadline, json_lines=False, max_bytes=64000)
        session.close_input()
        while session.selector.get_map():
            session.pump()
        proc.wait(timeout=max(0.001, deadline - time.monotonic()))
        if proc.returncode:
            raise CodexError(f"Codex command exited {proc.returncode}: {_safe(session.stderr.decode(errors='replace')[-4000:])}")
        return (session.partial.decode(errors="replace").strip(),
                session.stderr.decode(errors="replace").strip())
    except FileNotFoundError as error:
        raise CodexError("Codex CLI is not installed.", "configuration_error") from error
    except subprocess.TimeoutExpired as error:
        raise CodexError("Codex startup timed out.", "timeout") from error
    finally:
        if proc is not None:
            if session is not None:
                session.close()
            _stop_group(proc, _terminate_group, 0)
            for stream in (proc.stdout, proc.stderr):
                if stream:
                    stream.close()


def _version(env, cwd, deadline):
    version, _ = _command(["codex", "--version"], env, cwd, deadline)
    if version != f"codex-cli {CLI_VERSION}":
        raise CodexError(f"Codex CLI {CLI_VERSION} is required; installed version differs.", "configuration_error")
    return CLI_VERSION


def _login(env, cwd, deadline):
    try:
        stdout, stderr = _command(["codex", "login", "status"], env, cwd, deadline)
    except CodexError as error:
        if error.reason == "timeout":
            raise
        raise CodexError("Codex ChatGPT login status could not be verified.", "configuration_error") from error
    if [line for line in (stdout + "\n" + stderr).splitlines() if line.startswith("Logged in")] != ["Logged in using ChatGPT"]:
        raise CodexError("Codex must be logged in using ChatGPT with file-backed authentication.", "configuration_error")


def check_login() -> None:
    """Check only login status in isolated configuration; never read token contents."""
    with _profile(_settings("gpt-6.1-sol", "high"), auth=True) as (profile, env):
        _login(env, profile, time.monotonic() + 5)


def metadata(model: str, effort: str = "high") -> dict:
    """Nonsecret provenance only; no authentication or model requests."""
    settings = _settings(model, effort)
    with _profile(settings, auth=False) as (profile, env):
        version = _version(env, profile, time.monotonic() + 5)
    return {"codex_cli_version": version, **_fingerprints(settings)}


def _fingerprints(settings):
    catalog_hash = hashlib.sha256(CATALOG.read_bytes()).hexdigest()
    policy = {"settings": {**settings, "model_catalog_json": {"sha256": catalog_hash}}, "tools": TOOL_DEFINITIONS}
    return {"catalog_sha256": catalog_hash,
            "tool_policy_sha256": hashlib.sha256(json.dumps(policy, sort_keys=True).encode()).hexdigest()}


def _stop_group(proc, stop_process, grace):
    try:
        stop_process(proc, grace)
    finally:
        # The shared helper can return after the leader exits while descendants remain.
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


class _Session:
    """Bounded nonblocking stdio; drain both streams while writing requests."""

    def __init__(self, proc, deadline, *, json_lines=True, max_bytes=16_000_000):
        self.proc, self.deadline = proc, deadline
        self.json_lines, self.max_bytes = json_lines, max_bytes
        self.selector = selectors.DefaultSelector()
        self.messages = deque()
        self.partial = b""
        self.stderr = b""
        self.total = 0
        self.writing = b""
        self.stdout_open = True
        for stream in (proc.stdout, proc.stderr, proc.stdin):
            os.set_blocking(stream.fileno(), False)
        self.selector.register(proc.stdout, selectors.EVENT_READ)
        self.selector.register(proc.stderr, selectors.EVENT_READ)

    def pump(self):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise CodexError("Codex invocation timed out.", "timeout")
        ready = self.selector.select(remaining)
        if not ready:
            raise CodexError("Codex invocation timed out.", "timeout")
        for key, mask in ready:
            if mask & selectors.EVENT_WRITE:
                try:
                    written = os.write(key.fd, self.writing[:65536])
                except BrokenPipeError as error:
                    raise CodexError("Codex closed stdin before the request completed.") from error
                self.writing = self.writing[written:]
                if not self.writing:
                    self.selector.unregister(key.fileobj)
                continue
            chunk = os.read(key.fd, 65536)
            if not chunk:
                self.selector.unregister(key.fileobj)
                if key.fileobj is self.proc.stdout:
                    self.stdout_open = False
                    if self.json_lines and self.partial:
                        raise CodexError("Codex stdout ended with an incomplete JSON line.", "malformed_response")
                continue
            self.total += len(chunk)
            if self.total > self.max_bytes:
                raise CodexError("Codex protocol output exceeded its bounded buffer.", "malformed_response")
            if key.fileobj is self.proc.stderr:
                self.stderr = (self.stderr + chunk)[-64000:]
                continue
            self.partial += chunk
            if not self.json_lines:
                continue
            while b"\n" in self.partial:
                line, self.partial = self.partial.split(b"\n", 1)
                try:
                    message = json.loads(line)
                except (ValueError, UnicodeDecodeError) as error:
                    raise CodexError("Codex emitted malformed JSON.", "malformed_response") from error
                if not isinstance(message, dict):
                    raise CodexError("Codex emitted a non-object protocol message.", "malformed_response")
                self.messages.append(message)

    def send(self, message):
        self.writing = json.dumps(message, ensure_ascii=True).encode() + b"\n"
        self.selector.register(self.proc.stdin, selectors.EVENT_WRITE)
        while self.writing:
            self.pump()

    def receive(self):
        while not self.messages:
            if not self.stdout_open:
                details = _safe(self.stderr.decode(errors="replace")[-4000:])
                raise CodexError(f"Codex stdout closed before completion. {details}", "malformed_response")
            self.pump()
        return self.messages.popleft()

    def close_input(self):
        if self.proc.stdin is not None:
            try:
                self.selector.unregister(self.proc.stdin)
            except KeyError:
                pass
            self.proc.stdin.close()
            self.proc.stdin = None

    def close(self):
        self.selector.close()
        for stream in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
            if stream is not None and not stream.closed:
                os.set_blocking(stream.fileno(), True)


def invoke(prompt: str, *, model: str, effort: str = "high", system: str = "",
           cwd: str | Path | None = None, tools: bool = False, schema: dict | None = None,
           timeout: float = 120, stop_process) -> dict:
    """Run one fresh ephemeral thread, accepting only a complete final-answer turn."""
    deadline = time.monotonic() + timeout
    work_deadline = deadline - min(0.3, timeout / 4)
    settings = _settings(model, effort)
    workspace = Path(cwd).resolve() if cwd is not None else None
    if workspace is not None and not workspace.is_dir():
        raise CodexError("Codex working directory must exist.", "configuration_error")
    proc = session = None
    thread_id = turn_id = None
    events, requests, deferred = [], [], deque()
    tool_started, tool_called, tool_completed = {}, set(), set()
    final_items = {}
    usage = None
    completed = False
    request_id = 0

    def send(message):
        requests.append(_safe(message))
        session.send(message)

    def rpc(method, params):
        nonlocal request_id
        identifier = request_id
        request_id += 1
        send({"id": identifier, "method": method, "params": params})
        while True:
            message = session.receive()
            if "method" in message and "id" not in message:
                if message["method"] in {"remoteControl/status/changed", "account/updated"}:
                    handle(message)
                else:
                    deferred.append(message)
                continue
            events.append(_safe(message))
            if "error" in message:
                raise CodexError(f"Codex RPC error: {_safe(message['error'])}")
            if type(message.get("id")) is not int or message["id"] != identifier or "result" not in message or "method" in message:
                raise CodexError("Codex returned an unmatched RPC response.", "malformed_response")
            if not isinstance(message["result"], dict):
                raise CodexError("Codex RPC result is not an object.", "malformed_response")
            return message["result"]

    def scope(method, params):
        requires_thread = method != "thread/started" and method.startswith(("thread/", "turn/", "item/"))
        requires_turn = method.startswith("item/") or method == "thread/tokenUsage/updated"
        if (params.get("threadId", None if requires_thread else thread_id) != thread_id or
                params.get("turnId", None if requires_turn else turn_id) != turn_id):
            raise CodexError("Codex event thread/turn ID mismatch.", "malformed_response")

    def item_record(method, item):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise CodexError("Codex item lacks an ID.", "malformed_response")
        kind, identifier = item.get("type"), item["id"]
        if kind == "dynamicToolCall":
            if not tools or item.get("tool") not in {entry["name"] for entry in TOOL_DEFINITIONS} or item.get("namespace") is not None:
                raise CodexError("Codex emitted an unsupported tool record.", "malformed_response")
            if method == "item/started":
                if identifier in tool_started or item.get("status") != "inProgress":
                    raise CodexError("Codex tool start is duplicate or incomplete.", "malformed_response")
                tool_started[identifier] = item
            else:
                if (identifier not in tool_called or identifier in tool_completed or
                        item.get("status") != "completed" or item.get("success") is not True or
                        item.get("tool") != tool_started[identifier].get("tool") or
                        item.get("arguments") != tool_started[identifier].get("arguments")):
                    raise CodexError("Codex tool completion is failed or unmatched.", "malformed_response")
                tool_completed.add(identifier)
        elif kind not in {"agentMessage", "reasoning", "userMessage"}:
            raise CodexError("Codex emitted a built-in or unknown tool item.", "malformed_response")
        elif kind == "agentMessage" and method == "item/completed" and item.get("phase") == "final_answer":
            if identifier in final_items or not isinstance(item.get("text"), str) or not item["text"].strip():
                raise CodexError("Codex final answer is empty or duplicated.", "malformed_response")
            final_items[identifier] = item

    def handle(message):
        nonlocal usage, completed
        events.append(_safe(message))
        if "error" in message:
            raise CodexError(f"Codex RPC error: {_safe(message['error'])}")
        method, params = message.get("method"), message.get("params", {})
        if not isinstance(params, dict) or not isinstance(method, str):
            raise CodexError("Codex emitted an unexpected protocol response.", "malformed_response")
        scope(method, params)
        if "id" in message:
            if completed or method != "item/tool/call" or not tools:
                raise CodexError("Codex requested an unsupported tool or approval.", "malformed_response")
            identifier = params.get("callId")
            if not isinstance(identifier, str) or not identifier or type(message["id"]) not in (int, str):
                raise CodexError("Codex dynamic call has malformed request/call IDs.", "malformed_response")
            item = tool_started.get(identifier)
            if (not item or identifier in tool_called or params.get("namespace") is not None or
                    params.get("tool") != item.get("tool") or params.get("arguments") != item.get("arguments")):
                raise CodexError("Codex dynamic call is unsupported or unmatched.", "malformed_response")
            tool_called.add(identifier)
            roots = tuple((workspace / name).resolve() for name in ("templates", "references")
                          if (workspace / name).is_dir())
            payload = json.dumps({"name": params["tool"], "arguments": params["arguments"],
                                  "workspace": str(workspace), "readable_roots": [str(root) for root in roots]})
            remaining = work_deadline - time.monotonic()
            if remaining <= 0:
                raise CodexError("Codex invocation timed out.", "timeout")
            callback = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).with_name("codex_files.py"))],
                                      input=payload, text=True, capture_output=True, env=env, cwd=workspace,
                                      timeout=remaining, check=False)
            if callback.returncode:
                raise CodexError("Codex file callback failed.")
            try:
                result = json.loads(callback.stdout)
            except ValueError as error:
                raise CodexError("Codex file callback returned malformed output.", "malformed_response") from error
            if not isinstance(result, dict):
                raise CodexError("Codex file callback returned malformed output.", "malformed_response")
            send({"id": message["id"], "result": result})
            if result.get("success") is not True:
                raise CodexError("Codex file tool rejected the requested input.", "malformed_response")
        elif method in {"item/started", "item/completed"}:
            if completed:
                raise CodexError("Codex emitted an item after turn completion.", "malformed_response")
            item_record(method, params.get("item"))
        elif method == "thread/tokenUsage/updated":
            try:
                total = params["tokenUsage"]["total"]
                counts = [total["inputTokens"], total["outputTokens"]]
                if any(type(value) is not int or value < 0 for value in counts):
                    raise ValueError
                usage = dict(zip(("input_tokens", "output_tokens"), counts))
            except (KeyError, TypeError, ValueError) as error:
                raise CodexError("Codex token accounting is malformed.", "malformed_response") from error
        elif method == "turn/completed":
            turn = params.get("turn", {})
            if not isinstance(turn, dict):
                raise CodexError("Codex completed turn is malformed.", "malformed_response")
            if completed or turn.get("id") != turn_id or turn.get("status") != "completed" or turn.get("error"):
                raise CodexError(f"Codex turn did not complete successfully: {_safe(turn.get('error'))}", "malformed_response")
            if not isinstance(turn.get("items"), list):
                raise CodexError("Codex completed turn has no item evidence.", "malformed_response")
            for item in turn["items"]:
                if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                    raise CodexError("Codex completed turn contains malformed item evidence.", "malformed_response")
                if item.get("type") == "dynamicToolCall":
                    original = tool_started.get(item["id"], {})
                    if (item["id"] not in tool_completed or item.get("status") != "completed" or item.get("success") is not True or
                            any(item.get(key) != original.get(key) for key in ("tool", "arguments", "namespace"))):
                        raise CodexError("Codex completed turn contains unmatched tool evidence.", "malformed_response")
                elif item.get("type") not in {"agentMessage", "reasoning", "userMessage"}:
                    raise CodexError("Codex completed turn contains a built-in tool.", "malformed_response")
                elif (item.get("type") == "agentMessage" and item.get("phase") == "final_answer" and
                      item != final_items.get(item.get("id"))):
                    raise CodexError("Codex completed turn contains unmatched final output.", "malformed_response")
            if (len(final_items) != 1 or tool_started.keys() != tool_called or tool_called != tool_completed):
                raise CodexError("Codex turn lacks a final answer or complete tool evidence.", "malformed_response")
            final = next(iter(final_items.values()))
            if final not in turn["items"]:
                raise CodexError("Codex final answer is absent from completed turn evidence.", "malformed_response")
            completed = True
            session.close_input()
        elif method == "remoteControl/status/changed":
            if params.get("status") != "disabled":
                raise CodexError("Codex remote control must be disabled.", "configuration_error")
        elif method == "account/updated":
            if params.get("authMode") != "chatgpt" or params.get("reason") != "workspaceRoutingReady":
                raise CodexError("Codex account changed unexpectedly.", "configuration_error")
        elif method in _PASSIVE_NOTIFICATIONS:
            if method == "thread/started" and (not isinstance(params.get("thread"), dict) or params["thread"].get("id") != thread_id):
                raise CodexError("Codex thread-start notification ID mismatch.", "malformed_response")
            if method == "turn/started" and (not isinstance(params.get("turn"), dict) or params["turn"].get("id") != turn_id):
                raise CodexError("Codex turn-start notification ID mismatch.", "malformed_response")
        else:
            raise CodexError(f"Codex emitted an unsupported notification: {method}", "malformed_response")

    with _profile(settings, auth=True) as (profile, env):
        try:
            version = _version(env, profile, work_deadline)
            _login(env, profile, work_deadline)
            overrides = [argument for key, value in _flatten(settings) for argument in ("-c", f"{key}={_toml(value)}")]
            proc = subprocess.Popen(["codex", *overrides, "app-server", "--stdio", "--strict-config"],
                                    cwd=profile, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, start_new_session=True)
            session = _Session(proc, work_deadline)
            rpc("initialize", {"clientInfo": {"name": "causal_evals", "version": "0.6.0"},
                               "capabilities": {"experimentalApi": True}})
            send({"method": "initialized", "params": {}})
            if workspace is None:
                workspace = profile / "workspace"
                workspace.mkdir()
            thread = rpc("thread/start", {"model": model, "modelProvider": "openai", "cwd": str(workspace),
                         "approvalPolicy": "never", "sandbox": "read-only", "ephemeral": True,
                         "allowProviderModelFallback": False, "environments": [], "runtimeWorkspaceRoots": [],
                         "selectedCapabilityRoots": [], "dynamicTools": TOOL_DEFINITIONS if tools else [],
                         "baseInstructions": system, "developerInstructions": "", "config": settings})
            if thread.get("model") != model or thread.get("modelProvider") != "openai" or thread.get("instructionSources") != []:
                raise CodexError("Codex thread model/provider/instruction policy mismatch.", "malformed_response")
            thread_data = thread.get("thread")
            if not isinstance(thread_data, dict) or thread_data.get("turns", []) != []:
                raise CodexError("Codex thread response is malformed or includes prior turns.", "malformed_response")
            thread_id = thread_data.get("id")
            if not isinstance(thread_id, str) or not thread_id:
                raise CodexError("Codex thread response lacks an ID.", "malformed_response")
            params = {"threadId": thread_id, "input": [{"type": "text", "text": prompt}],
                      "model": model, "effort": effort, "environments": [], "runtimeWorkspaceRoots": []}
            if schema is not None:
                params["outputSchema"] = schema
            turn = rpc("turn/start", params).get("turn", {})
            if not isinstance(turn, dict):
                raise CodexError("Codex turn response is malformed.", "malformed_response")
            turn_id = turn.get("id")
            if not isinstance(turn_id, str) or not turn_id or turn.get("status") != "inProgress":
                raise CodexError("Codex turn response is invalid.", "malformed_response")
            while session.stdout_open or session.messages or deferred:
                message = deferred.popleft() if deferred else session.receive()
                handle(message)
                if completed:
                    while session.selector.get_map():
                        session.pump()
                    while session.messages:
                        handle(session.messages.popleft())
                    break
            remaining = work_deadline - time.monotonic()
            proc.wait(timeout=max(0.001, remaining))
            if proc.returncode:
                raise CodexError(f"Codex exited {proc.returncode}: {_safe(session.stderr.decode(errors='replace')[-4000:])}")
            if not completed or usage is None:
                raise CodexError("Codex lacks completed turn/token accounting.", "malformed_response")
            return {"text": next(iter(final_items.values()))["text"], "usage": usage, "thread_id": thread_id,
                    "turn_id": turn_id, "model": model, "provider": "openai", "events": events, "requests": requests,
                    "codex_cli_version": version, **_fingerprints(settings)}
        except (CodexError, OSError, subprocess.TimeoutExpired) as error:
            if isinstance(error, CodexError):
                failure = error
            elif isinstance(error, (subprocess.TimeoutExpired, TimeoutError)):
                failure = CodexError("Codex invocation timed out.", "timeout")
            else:
                failure = CodexError(f"Codex transport failed: {_safe(str(error))}")
            failure.evidence = {"events": events, "requests": requests, "thread_id": thread_id,
                                "turn_id": turn_id, "model": model, "provider": "openai",
                                "stderr": _safe(session.stderr.decode(errors="replace")) if session else ""}
            if failure is error:
                raise
            raise failure from error
        finally:
            if proc is not None:
                if session is not None:
                    if not completed and thread_id and turn_id and proc.poll() is None:
                        session.deadline = min(deadline, time.monotonic() + 0.15)
                        try:
                            send({"id": request_id, "method": "turn/interrupt",
                                  "params": {"threadId": thread_id, "turnId": turn_id}})
                            while time.monotonic() < session.deadline:
                                reply = session.receive()
                                events.append(_safe(reply))
                                if reply.get("method") == "turn/completed":
                                    break
                        except (CodexError, OSError):
                            pass
                    session.close_input()
                    session.close()
                try:
                    _stop_group(proc, stop_process, max(0, min(0.1, deadline - time.monotonic())))
                finally:
                    for stream in (proc.stdin, proc.stdout, proc.stderr):
                        if stream is not None:
                            stream.close()
