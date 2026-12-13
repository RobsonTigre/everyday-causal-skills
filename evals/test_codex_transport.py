"""Offline contract tests through a fake Codex executable and its stdio protocol."""
import json
import os
import shutil
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import codex_backend
import pytest
from scorer import _terminate_group


@pytest.fixture
def codex_runtime(tmp_path, monkeypatch):
    """Never use the real CLI, profile, login, or provider in these tests."""
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    home = runtime / "home"
    original = home / ".codex"
    original.mkdir(parents=True)
    (original / "auth.json").write_text('{"fixture":"not-a-credential"}')
    scenario = runtime / "scenario.json"
    scenario.write_text("{}")
    log = runtime / "requests.jsonl"
    executable = runtime / "codex"
    executable.write_text(f"#!{sys.executable}\n" + textwrap.dedent(r'''
        import json, os, pathlib, stat, subprocess, sys, time
        root = pathlib.Path(__file__).parent
        scenario = json.loads((root / "scenario.json").read_text())
        def log(value):
            with (root / "requests.jsonl").open("a") as stream:
                stream.write(json.dumps(value) + "\n")
        def send(value):
            print(json.dumps(value), flush=True)
        def receive():
            line = sys.stdin.readline()
            if not line:
                sys.exit(0)
            value = json.loads(line)
            log(value)
            return value
        if "--version" in sys.argv:
            time.sleep(scenario.get("version_delay", 0))
            if scenario.get("version_warning"):
                print(scenario["version_warning"], file=sys.stderr)
            print("codex-cli " + scenario.get("version", "0.177.1"))
            sys.exit(0)
        if "login" in sys.argv:
            print(scenario.get("login", "Logged in using ChatGPT"), file=sys.stderr)
            sys.exit(scenario.get("login_exit", 0))
        assert "app-server" in sys.argv and "--stdio" in sys.argv
        assert "--strict-config" in sys.argv
        profile = pathlib.Path(os.environ["CODEX_HOME"])
        assert stat.S_IMODE(profile.stat().st_mode) == 0o700
        assert (profile / "auth.json").is_symlink()
        assert (profile / "auth.lock").is_symlink()
        assert not (profile / "AGENTS.md").exists()
        assert not any(k.startswith("OPENAI_") for k in os.environ)
        assert "HTTP_PROXY" not in os.environ
        config = (profile / "config.toml").read_text()
        assert 'forced_login_method = "chatgpt"' in config
        assert 'cli_auth_credentials_store = "file"' in config
        assert 'shell_tool = false' in config and 'model_provider = "openai"' in config
        log({"profile": str(profile), "pid": os.getpid(), "argv": sys.argv})
        thread = "thread-" + str(os.getpid())
        turn = "turn-" + str(os.getpid())
        initial = receive()
        assert initial["method"] == "initialize"
        send({"id": initial["id"], "result": {"userAgent": "fixture"}})
        assert receive()["method"] == "initialized"
        send({"method": "remoteControl/status/changed", "params": {
            "status": scenario.get("remote_control_status", "disabled"),
            "serverName": "offline-fixture", "installationId": "fixture-installation",
            "environmentId": None}})
        if "account_update" in scenario:
            send({"method": "account/updated", "params": scenario["account_update"]})
        if scenario.get("config_warning"):
            send({"method": "configWarning", "params": {
                "summary": "Codex's Linux sandbox uses bubblewrap and needs access to create user namespaces.",
                "details": None}})
        start = receive()
        params = start["params"]
        assert start["method"] == "thread/start"
        assert params["model"] == "gpt-6.1-sol" and params["modelProvider"] == "openai"
        assert params["ephemeral"] is True and params["approvalPolicy"] == "never"
        assert params["sandbox"] == "read-only"
        assert params["environments"] == [] and params["runtimeWorkspaceRoots"] == []
        assert params["selectedCapabilityRoots"] == []
        names = [tool["name"] for tool in params["dynamicTools"]]
        assert names in [[], ["Read", "Glob", "Grep"]]
        send({"method": "thread/started", "params": {"thread": {"id": thread}}})
        send({"id": start["id"], "result": {"thread": {"id": thread},
              "model": scenario.get("model", "gpt-6.1-sol"),
              "modelProvider": scenario.get("provider", "openai"),
              "instructionSources": scenario.get("instructions", [])}})
        send({"method": "warning", "params": {"threadId": thread,
              "message": "Under-development features enabled: skip_host_skill_discovery."}})
        begin = receive()
        assert begin["method"] == "turn/start" and begin["params"]["threadId"] == thread
        send({"method": "turn/started", "params": {"threadId": thread,
              "turn": {"id": turn, "status": "inProgress", "items": []}}})
        send({"id": begin["id"], "result": {"turn": {"id": turn, "status": "inProgress", "items": []}}})
        def note(method, extra):
            send({"method": method, "params": {"threadId": thread, "turnId": turn, **extra}})
        kind = scenario.get("kind", "valid")
        if kind == "timeout":
            worker = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
            log({"worker": worker.pid})
            while True:
                request = receive()
                if request.get("method") == "turn/interrupt":
                    worker.terminate()
                    worker.wait()
                    send({"id": request["id"], "result": {}})
                    send({"method": "turn/completed", "params": {"threadId": thread,
                         "turn": {"id": turn, "status": "interrupted", "items": []}}})
        if kind == "malformed":
            print("{invalid", flush=True)
            sys.exit(0)
        if kind == "rpc_error":
            send({"id": 999, "error": {"code": -1, "message": "synthetic error Bearer secret-token"}})
            sys.exit(0)
        if kind == "server_request":
            send({"id": 90, "method": "item/commandExecution/requestApproval", "params": {}})
        plan_search = kind == "plan_search" and bool(names)
        if plan_search or kind in ["read", "unknown_tool", "unmatched_tool", "failed_tool",
                                   "read_auth", "tool_payload_mismatch", "grep_timeout"]:
            name = "Grep" if kind == "grep_timeout" else "exec_command" if kind == "unknown_tool" else "Read"
            arguments = ({"pattern": "(a+)+$", "path": "slow.txt"} if kind == "grep_timeout" else
                         {"file_path": "auth.json" if kind == "read_auth" else scenario.get("file", "sample.txt")})
            if plan_search:
                workspace = pathlib.Path(params["cwd"])
                log({"workspace_entries": sorted(p.name for p in workspace.iterdir())})
                name = "Glob"
                arguments = {"pattern": scenario.get("pattern", "**/plan.md"), "path": "docs/causal-plans"}
            tool = {"id": "call-1", "type": "dynamicToolCall", "tool": name,
                    "arguments": arguments, "status": "inProgress", "namespace": None}
            if kind != "unmatched_tool":
                note("item/started", {"item": tool, "startedAtMs": 0})
            send({"id": 90, "method": "item/tool/call", "params": {
                "threadId": thread, "turnId": turn, "callId": "call-1",
                "namespace": None, "tool": name, "arguments": arguments}})
            response = receive()
            if kind == "grep_timeout":
                assert response["method"] == "turn/interrupt"
                send({"id": response["id"], "result": {}})
                send({"method": "turn/completed", "params": {"threadId": thread,
                      "turn": {"id": turn, "status": "interrupted", "items": []}}})
                for line in sys.stdin:
                    log(json.loads(line))
                sys.exit(0)
            if kind == "read_auth":
                assert response["result"]["success"] is False
                assert "fixture" not in json.dumps(response)
                sys.exit(0)
            assert response["id"] == 90 and response["result"]["success"] is True
            if not plan_search:
                assert "staged file contents" in response["result"]["contentItems"][0]["text"]
            tool.update(status="completed", success=kind != "failed_tool", contentItems=response["result"]["contentItems"])
            note("item/completed", {"item": tool, "completedAtMs": 1})
        if kind == "builtin":
            note("item/completed", {"item": {"id": "shell", "type": "commandExecution"}, "completedAtMs": 1})
        if kind == "id_mismatch":
            turn = "wrong-turn"
        if kind == "missing_ids":
            send({"method": "item/completed", "params": {"item": {"id": "extra", "type": "reasoning"}}})
        schema = begin["params"].get("outputSchema")
        output = scenario.get("reply", "Synthetic response")
        if schema:
            count = schema["properties"]["answers"].get("minItems", 1)
            output = scenario.get("schema_reply", json.dumps({"answers": [True] * count}))
        final = {"id": "message-1", "type": "agentMessage", "text": output,
                 "phase": "commentary" if kind == "commentary" else "final_answer"}
        note("item/completed", {"item": final, "completedAtMs": 2})
        if kind != "no_usage":
            note("thread/tokenUsage/updated", {"tokenUsage": {"last": {
                 "inputTokens": 12, "outputTokens": 7, "cachedInputTokens": 0,
                 "reasoningOutputTokens": 0, "totalTokens": 19}, "total": {
                 "inputTokens": 24 if kind == "cumulative_usage" else 12,
                 "outputTokens": 14 if kind == "cumulative_usage" else 7,
                 "cachedInputTokens": 0, "reasoningOutputTokens": 0, "totalTokens": 19}}})
        if kind != "incomplete":
            items = [final]
            if kind == "hidden_final":
                items.append({**final, "id": "hidden-final"})
            if kind == "tool_payload_mismatch":
                items.append({**tool, "tool": "exec_command"})
            send({"method": "turn/completed", "params": {"threadId": thread, "turn": {
                 "id": turn, "status": "failed" if kind == "failed_turn" else "completed", "items": items,
                 "error": {"message": "provider rejected"} if kind == "failed_turn" else None}}})
        if kind == "nonzero":
            sys.exit(9)
        if kind == "closed_streams_hang":
            os.close(1)
            os.close(2)
            time.sleep(30)
        if kind == "post_parent_exit":
            ready = root / "worker-ready"
            worker = subprocess.Popen([sys.executable, "-c",
                "import pathlib,signal,sys,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); "
                "pathlib.Path(sys.argv[1]).touch(); time.sleep(30)", str(ready)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            log({"worker": worker.pid})
            while not ready.exists():
                time.sleep(0.001)
        for line in sys.stdin:
            log(json.loads(line))
    '''))
    executable.chmod(0o755)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(original))
    monkeypatch.setenv("PATH", str(runtime) + os.pathsep + os.environ["PATH"])
    for key in list(os.environ):
        if key.startswith(("OPENAI_", "AZURE_OPENAI_")):
            monkeypatch.delenv(key)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "sample.txt").write_text("staged file contents")
    return {"runtime": runtime, "scenario": scenario, "log": log, "executable": executable,
            "home": home, "original": original, "workspace": workspace,
            "config": {"backend": "codex-cli", "model": "gpt-6.1-sol",
                       "judge": {"model": "gpt-6.1-sol", "max_attempts": 1, "retry_backoff": 0},
                       "skill": {"max_attempts": 1, "retry_backoff": 0}}}


def call(runtime, **kwargs):
    return codex_backend.invoke("Frozen prompt", model="gpt-6.1-sol", system="Frozen system",
                                cwd=runtime["workspace"], timeout=3, stop_process=_terminate_group, **kwargs)


def set_scenario(runtime, **values):
    runtime["scenario"].write_text(json.dumps(values))


def test_generation_and_strict_judge_use_distinct_fresh_threads(codex_runtime):
    generation = call(codex_runtime)
    schema = {"type": "object", "properties": {"answers": {"type": "array", "minItems": 2,
              "maxItems": 2, "items": {"type": "boolean"}}}, "required": ["answers"], "additionalProperties": False}
    judge = call(codex_runtime, schema=schema)
    assert generation["text"] == "Synthetic response"
    assert json.loads(judge["text"]) == {"answers": [True, True]}
    assert generation["thread_id"] != judge["thread_id"]
    assert generation["usage"] == {"input_tokens": 12, "output_tokens": 7}
    assert generation["model"] == "gpt-6.1-sol" and generation["provider"] == "openai"
    assert generation["events"] and generation["requests"]
    records = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    assert all(not Path(record["profile"]).exists() for record in records if "profile" in record)
    assert (codex_runtime["original"] / "auth.json").read_text() == '{"fixture":"not-a-credential"}'


def test_disabled_remote_control_startup_is_retained(codex_runtime):
    result = call(codex_runtime)
    status, = [event for event in result["events"]
               if event.get("method") == "remoteControl/status/changed"]
    assert status["params"]["status"] == "disabled"
    assert result["text"] == "Synthetic response"


def test_native_thread_start_warning_is_retained(codex_runtime):
    result = call(codex_runtime)
    warning, = [event for event in result["events"] if event.get("method") == "warning"]
    assert warning["params"]["threadId"] == result["thread_id"]
    assert "skip_host_skill_discovery" in warning["params"]["message"]
    assert result["text"] == "Synthetic response"


@pytest.mark.parametrize("status", ["connecting", "connected", "errored", "unknown", None])
def test_remote_control_must_be_disabled_before_a_model_turn(codex_runtime, status):
    set_scenario(codex_runtime, remote_control_status=status)
    with pytest.raises(codex_backend.CodexError) as failure:
        call(codex_runtime)
    assert failure.value.reason == "configuration_error"
    assert "remote control must be disabled" in str(failure.value)
    assert any(event.get("method") == "remoteControl/status/changed"
               for event in failure.value.evidence["events"])
    assert not any(request.get("method") == "turn/start"
                   for request in failure.value.evidence["requests"])


def test_chatgpt_workspace_routing_ready_is_retained(codex_runtime):
    set_scenario(codex_runtime, account_update={
        "authMode": "chatgpt", "planType": "plus", "reason": "workspaceRoutingReady"})
    result = call(codex_runtime)
    account, = [event for event in result["events"] if event.get("method") == "account/updated"]
    assert account["params"]["reason"] == "workspaceRoutingReady"
    assert result["text"] == "Synthetic response"


@pytest.mark.parametrize("mode,reason", [
    ("apiKey", "workspaceRoutingReady"), ("chatgptAuthTokens", "workspaceRoutingReady"),
    (None, "workspaceRoutingReady"), ("chatgpt", None), ("chatgpt", "unknown"),
])
def test_account_changes_are_rejected_before_a_model_turn(codex_runtime, mode, reason):
    set_scenario(codex_runtime, account_update={"authMode": mode, "reason": reason})
    with pytest.raises(codex_backend.CodexError) as failure:
        call(codex_runtime)
    assert failure.value.reason == "configuration_error"
    assert "account changed unexpectedly" in str(failure.value)
    assert not any(request.get("method") == "turn/start"
                   for request in failure.value.evidence["requests"])


def test_dynamic_read_uses_the_real_confined_file_tools(codex_runtime):
    set_scenario(codex_runtime, kind="read")
    result = call(codex_runtime, tools=True)
    assert result["text"] == "Synthetic response"
    assert any(event.get("method") == "item/tool/call" for event in result["events"])


def test_fresh_thread_uses_cumulative_tokens_across_model_steps(codex_runtime):
    set_scenario(codex_runtime, kind="cumulative_usage")
    assert call(codex_runtime)["usage"] == {"input_tokens": 24, "output_tokens": 14}


def test_completed_turn_cannot_rewrite_its_recorded_tool(codex_runtime):
    set_scenario(codex_runtime, kind="tool_payload_mismatch")
    started = time.monotonic()
    with pytest.raises(codex_backend.CodexError):
        call(codex_runtime, tools=True)
    assert time.monotonic() - started < 1


@pytest.mark.parametrize("kind", ["malformed", "incomplete", "rpc_error", "server_request",
                                    "unknown_tool", "unmatched_tool", "failed_tool", "builtin",
                                    "id_mismatch", "missing_ids", "hidden_final", "commentary", "failed_turn", "nonzero", "no_usage"])
def test_invalid_protocol_is_never_a_measurement(codex_runtime, kind):
    set_scenario(codex_runtime, kind=kind)
    with pytest.raises(codex_backend.CodexError) as failure:
        call(codex_runtime, tools=kind in {"unknown_tool", "unmatched_tool", "failed_tool"})
    assert failure.value.reason in {"malformed_response", "transport_error", "timeout"}
    assert "secret-token" not in str(failure.value)


@pytest.mark.parametrize("override", [{"model": "other"}, {"provider": "other"}, {"instructions": ["AGENTS.md"]}])
def test_thread_policy_mismatch_fails_closed(codex_runtime, override):
    set_scenario(codex_runtime, **override)
    with pytest.raises(codex_backend.CodexError, match="thread"):
        call(codex_runtime)


def test_judge_cannot_request_dynamic_tools(codex_runtime):
    set_scenario(codex_runtime, kind="read")
    with pytest.raises(codex_backend.CodexError):
        call(codex_runtime, tools=False)


def test_login_and_version_reject_api_auth_and_overrides(codex_runtime, monkeypatch):
    codex_backend.check_login()
    info = codex_backend.metadata("gpt-6.1-sol")
    assert info["codex_cli_version"] == "0.177.1"
    assert len(info["catalog_sha256"]) == 64 and len(info["tool_policy_sha256"]) == 64
    set_scenario(codex_runtime, login="Logged in using an API key")
    with pytest.raises(codex_backend.CodexError) as failure:
        codex_backend.check_login()
    assert failure.value.reason == "configuration_error"
    monkeypatch.setenv("OPENAI_BASE_URL", "https://invalid.local")
    with pytest.raises(codex_backend.CodexError, match="override"):
        codex_backend.check_login()
    set_scenario(codex_runtime, version="0.178.0")
    with pytest.raises(codex_backend.CodexError, match="0.177.1"):
        codex_backend.metadata("gpt-6.1-sol")


def test_timeout_interrupts_and_reaps_owned_processes(codex_runtime):
    set_scenario(codex_runtime, kind="timeout")
    started = time.monotonic()
    with pytest.raises(codex_backend.CodexError) as failure:
        codex_backend.invoke("prompt", model="gpt-6.1-sol", cwd=codex_runtime["workspace"],
                             timeout=0.8, stop_process=_terminate_group)
    assert failure.value.reason == "timeout"
    assert time.monotonic() - started < 2
    records = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    assert any(record.get("method") == "turn/interrupt" for record in records)
    for record in records:
        if "profile" in record:
            assert not Path(record["profile"]).exists()
        for key in ("pid", "worker"):
            if key in record:
                with pytest.raises(ProcessLookupError):
                    os.kill(record[key], 0)


def test_callback_regex_obeys_remaining_invocation_deadline_and_reaps_both_processes(codex_runtime, monkeypatch):
    set_scenario(codex_runtime, kind="grep_timeout", version_delay=0.2)
    (codex_runtime["workspace"] / "slow.txt").write_text("a" * 30 + "!\n")
    spawned = []
    original_spawn = subprocess.Popen

    def track_process(*args, **kwargs):
        process = original_spawn(*args, **kwargs)
        spawned.append((process, args[0]))
        return process

    def watchdog(_signal, _frame):
        raise AssertionError("file callback exceeded the invocation deadline")

    monkeypatch.setattr(subprocess, "Popen", track_process)
    previous = signal.signal(signal.SIGALRM, watchdog)
    signal.alarm(3)
    started = time.monotonic()
    try:
        with pytest.raises(codex_backend.CodexError) as failure:
            codex_backend.invoke("prompt", model="gpt-6.1-sol", cwd=codex_runtime["workspace"],
                                 tools=True, timeout=0.8, stop_process=_terminate_group)
        assert failure.value.reason == "timeout"
        assert time.monotonic() - started < 1.2
        evidence = failure.value.evidence
        assert evidence["thread_id"] and evidence["turn_id"]
        assert any(event.get("method") == "item/tool/call" and event["params"]["tool"] == "Grep"
                   for event in evidence["events"])
        assert evidence["requests"]
        callbacks = [process for process, argv in spawned if Path(argv[-1]).name == "codex_files.py"]
        assert len(callbacks) == 1
        records = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
        assert any(record.get("method") == "turn/interrupt" for record in records)
        assert any("pid" in record for record in records)
        for process, _ in spawned:
            with pytest.raises(ProcessLookupError):
                os.kill(process.pid, 0)
            with pytest.raises(ChildProcessError):
                os.waitpid(process.pid, os.WNOHANG)
        assert all(not Path(record["profile"]).exists() for record in records if "profile" in record)
    except BaseException:
        for process, _ in spawned:
            if process.poll() is None:
                process.kill()
            process.wait()
        raise
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


def test_default_workspace_cannot_read_linked_credentials(codex_runtime):
    set_scenario(codex_runtime, kind="read_auth")
    with pytest.raises(codex_backend.CodexError) as failure:
        codex_backend.invoke("prompt", model="gpt-6.1-sol", tools=True, timeout=3,
                             stop_process=_terminate_group)
    assert failure.value.reason == "malformed_response"
    assert "not-a-credential" not in json.dumps(failure.value.evidence)


def test_exit_timeout_preserves_the_failed_attempt_evidence(codex_runtime):
    set_scenario(codex_runtime, kind="closed_streams_hang")
    with pytest.raises(codex_backend.CodexError) as failure:
        codex_backend.invoke("prompt", model="gpt-6.1-sol", cwd=codex_runtime["workspace"],
                             timeout=0.6, stop_process=_terminate_group)
    assert failure.value.reason == "timeout"
    assert failure.value.evidence["thread_id"]
    assert failure.value.evidence["requests"] and failure.value.evidence["events"]


def test_failed_login_and_missing_file_are_configuration_errors(codex_runtime):
    set_scenario(codex_runtime, login="Not logged in", login_exit=1)
    with pytest.raises(codex_backend.CodexError) as failure:
        codex_backend.check_login()
    assert failure.value.reason == "configuration_error"
    (codex_runtime["original"] / "auth.json").unlink()
    with pytest.raises(codex_backend.CodexError) as failure:
        codex_backend.check_login()
    assert failure.value.reason == "configuration_error"


def test_chatgpt_status_accepts_the_temporary_home_helper_warning(codex_runtime):
    set_scenario(codex_runtime, login="WARNING: could not create PATH aliases\nLogged in using ChatGPT")
    codex_backend.check_login()


def test_version_accepts_the_installed_temporary_home_helper_warning(codex_runtime):
    set_scenario(codex_runtime, version_warning="WARNING: Cannot create Codex helper binaries inside /tmp")
    assert codex_backend.metadata("gpt-6.1-sol")["codex_cli_version"] == "0.177.1"


def test_documented_configuration_warnings_are_retained_without_invalidating_turns(codex_runtime):
    set_scenario(codex_runtime, config_warning=True)
    result = call(codex_runtime)
    warning, = [event for event in result["events"] if event.get("method") == "configWarning"]
    assert "bubblewrap" in warning["params"]["summary"]


def test_policy_digest_survives_an_identical_checkout_copy(codex_runtime, tmp_path):
    original = codex_backend.metadata("gpt-6.1-sol")
    clone = tmp_path / "equivalent-checkout"
    clone.mkdir()
    source = Path(codex_backend.__file__).parent
    for name in ("codex_backend.py", "codex_models.json"):
        shutil.copyfile(source / name, clone / name)
    env = {**os.environ, "PYTHONPATH": os.pathsep.join((str(clone), str(source)))}
    code = ("import codex_backend,json; from scorer import _terminate_group; "
            "print(json.dumps([codex_backend.metadata('gpt-6.1-sol'), "
            f"codex_backend.invoke('prompt',model='gpt-6.1-sol',cwd={str(codex_runtime['workspace'])!r},"
            "timeout=3,stop_process=_terminate_group)]))")
    process = subprocess.run([sys.executable, "-c", code], cwd=clone, env=env,
                             capture_output=True, text=True, timeout=5, check=False)
    assert process.returncode == 0, process.stderr
    copied_metadata, copied_invoke = json.loads(process.stdout)
    assert copied_metadata == original
    assert copied_invoke["tool_policy_sha256"] == original["tool_policy_sha256"]


@pytest.mark.skipif(sys.platform != "linux", reason="Linux subreaper verifies orphan cleanup in an isolated test driver")
def test_post_parent_exit_worker_is_killed_and_reaped(codex_runtime):
    set_scenario(codex_runtime, kind="post_parent_exit")
    code = textwrap.dedent(f'''
        import ctypes, json, os, pathlib, signal, time
        import codex_backend
        from scorer import _terminate_group
        assert ctypes.CDLL(None).prctl(36, 1, 0, 0, 0) == 0
        codex_backend.invoke('prompt', model='gpt-6.1-sol', cwd={str(codex_runtime['workspace'])!r},
                             timeout=3, stop_process=_terminate_group)
        records = [json.loads(line) for line in pathlib.Path({str(codex_runtime['log'])!r}).read_text().splitlines()]
        worker = next(record['worker'] for record in records if 'worker' in record)
        reaped = False
        try:
            deadline = time.monotonic() + 0.5
            while time.monotonic() < deadline:
                found, status = os.waitpid(worker, os.WNOHANG)
                if found:
                    reaped = True
                    break
                time.sleep(0.005)
            assert reaped, 'task-owned descendant survived its parent and cleanup'
        finally:
            if not reaped:
                os.kill(worker, signal.SIGKILL)
                os.waitpid(worker, 0)
    ''')
    env = {**os.environ, "PYTHONPATH": str(Path(codex_backend.__file__).parent)}
    process = subprocess.run([sys.executable, "-c", code], env=env,
                             capture_output=True, text=True, timeout=5, check=False)
    assert process.returncode == 0, process.stderr
