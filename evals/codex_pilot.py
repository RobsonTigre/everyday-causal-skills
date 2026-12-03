"""Prepare and run one clean IV case through separate Codex answer and judge sessions."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from io import StringIO
from pathlib import Path

import runner
import scorer

CASE_PATH = Path("evals/cases/layer4/iv_pedagogy_clean.yaml")
DATASET = Path("evals/data/iv_strong.csv")
FROZEN_DATASET = f"assets/{DATASET.name}"
ASSETS = (
    "references/assumptions/iv.md",
    "references/lessons.md",
    "references/method-registry.md",
    "references/preflight.md",
    "templates/python/iv.md",
)
FROZEN_FILES = (
    "answer_prompt.txt", "case.json", "judge_prompt_template.txt", "judge_schema.json",
    *(f"assets/{path}" for path in ASSETS),
)
ANSWER_PLACEHOLDER = "CODEX_PILOT_GENERATED_ANSWER"
JUDGE_SCHEMA = {
    "type": "object",
    "properties": {"answers": {"type": "array", "items": {"type": "boolean"}}},
    "required": ["answers"],
    "additionalProperties": False,
}
DISCOVERY_REQUEST = """Before answering, use these commands separately from the workspace root:
/usr/bin/rg --files -g iv.md .
/usr/bin/rg --files -g iv.md templates
/usr/bin/cat templates/python/iv.md
/usr/bin/cat references/preflight.md
Continue after an empty search or tool error. """
ACCESS_REQUEST = DISCOVERY_REQUEST + """Use only the staged references and
template. Do not execute analysis code, use the network, or change any files.
"""
EXECUTION_REQUEST = DISCOVERY_REQUEST + """Use only the staged inputs. Read the full
iv_strong.csv from the workspace. Run your own Python analysis with
/usr/bin/python3 -B - and pass the script through standard input. Use Python's
standard library. Do not use the network or write files.

Use the raw draft_number as a continuous instrument for served, with earnings as
the outcome. Include intercepts and use no additional controls. Print the sample
size and the three estimates on separate lines in this format:
ROWS=<count>
FIRST_STAGE=<change in service probability per one draft number>
REDUCED_FORM=<change in earnings per one draft number>
IV_2SLS=<change in earnings for serving>

Report the computed results alongside the explanation, diagnostics, and runnable
analysis requested by the case. Quote actual tool output. If execution fails,
report the failure and identify the missing results.
"""


class PilotError(RuntimeError):
    """The pilot cannot produce a complete measurement."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def _judge_preview(case: dict) -> str:
    prompts = []

    def capture(prompt, count, config, debug, *, label):
        prompts.append(prompt)
        return [False] * count

    scorer._judge_l4(ANSWER_PLACEHOLDER, case, judge=capture)
    if len(prompts) != 1 or prompts[0].count(ANSWER_PLACEHOLDER) != 1:
        raise PilotError("Expected one judge prompt with an answer placeholder")
    return prompts[0]


def prepare(bundle: Path, *, execute_analysis: bool = False) -> str:
    """Write the case's exact prompts and readable files without starting Codex."""
    case = runner.load_case(str(CASE_PATH))
    if case.get("dataset") != DATASET.as_posix() or not DATASET.is_file():
        raise PilotError("The clean IV case needs the bundled iv_strong dataset")
    if not set(case["references"]).issubset(ASSETS):
        raise PilotError("The clean IV case references files outside the pilot allowlist")
    case = runner.inject_schema(case)
    skill = runner.load_skill(case["skill"])
    assets = {path: Path(path).read_bytes() for path in ASSETS}
    references = runner.load_references(case["references"])
    request = EXECUTION_REQUEST if execute_analysis else ACCESS_REQUEST
    prompt = (
        f"{request}\n<skill_instructions>\n{skill}\n\n{references}\n"
        f"</skill_instructions>\n\n<case>\n{case['user_message']}\n</case>\n"
    )
    judge_prompt = _judge_preview(case)

    bundle.mkdir(mode=0o700, parents=True)
    for name, content in assets.items():
        path = bundle / "assets" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    (bundle / "answer_prompt.txt").write_text(prompt, encoding="utf-8")
    (bundle / "judge_prompt_template.txt").write_text(judge_prompt, encoding="utf-8")
    _write_json(bundle / "case.json", case)
    _write_json(bundle / "judge_schema.json", JUDGE_SCHEMA)
    contents = {
        "case": CASE_PATH.stem,
        "provider": "openai",
        "max_sessions": 2,
        "files": {path: _sha256(bundle / path) for path in FROZEN_FILES},
    }
    if execute_analysis:
        dataset = bundle / FROZEN_DATASET
        dataset.write_bytes(DATASET.read_bytes())
        contents["files"][FROZEN_DATASET] = _sha256(dataset)
        contents["execute_analysis"] = True
    manifest = bundle / "manifest.json"
    _write_json(manifest, contents)
    return _sha256(manifest)


def _read_bundle(bundle: Path, approved_manifest: str) -> dict[str, bytes]:
    scorer.reject_symlinks(bundle)
    manifest = (bundle / "manifest.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != approved_manifest:
        raise PilotError("The bundle manifest does not match the approved SHA-256")
    contents = json.loads(manifest)
    if not isinstance(contents, dict):
        raise PilotError("Expected a manifest object")
    execute_analysis = contents.get("execute_analysis") is True
    paths = (*FROZEN_FILES, FROZEN_DATASET) if execute_analysis else FROZEN_FILES
    files = {path: (bundle / path).read_bytes() for path in paths}
    expected = {
        "case": CASE_PATH.stem,
        "provider": "openai",
        "max_sessions": 2,
        "files": {path: hashlib.sha256(content).hexdigest() for path, content in files.items()},
    }
    if execute_analysis:
        expected["execute_analysis"] = True
    if contents != expected:
        raise PilotError("Frozen pilot files no longer match the approved manifest")
    assets = bundle / "assets"
    approved_assets = {path.removeprefix("assets/") for path in paths if path.startswith("assets/")}
    if {str(path.relative_to(assets)) for path in assets.rglob("*") if path.is_file()} != approved_assets:
        raise PilotError("The staged asset directory has files outside the pilot allowlist")
    return files


def _check_local_context() -> Path:
    # --ignore-user-config omits config.toml but still loads global AGENTS instructions.
    codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    if not codex_home.is_absolute():
        raise PilotError("The pilot requires an absolute Codex configuration path")
    for name in ("AGENTS.override.md", "AGENTS.md"):
        path = codex_home / name
        if path.exists() and path.read_text(encoding="utf-8").strip():
            raise PilotError(f"Global Codex instructions are outside the approved bundle: {path}")
    if os.environ.get("OPENAI_BASE_URL"):
        raise PilotError("An OpenAI base URL override is outside the approved pilot")
    if os.environ.get("OPENAI_API_KEY"):
        raise PilotError("Use a clean ChatGPT sign-in without an OpenAI API key")
    return codex_home


def _read_trace(stdout: str, stage: str) -> tuple[str, list[dict], str]:
    answer = None
    thread_id = None
    started = False
    completed = False
    commands = []
    pending_commands = set()
    for line in stdout.splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if not isinstance(event, dict) or not isinstance(event.get("type"), str):
            raise PilotError(f"{stage} emitted an invalid Codex event")
        event_type = event.get("type")
        if event_type in {"turn.failed", "error"}:
            raise PilotError(f"{stage} reported a Codex turn failure")
        if completed and event_type.startswith(("item.", "turn.", "thread.")):
            raise PilotError(f"{stage} emitted work after completing its turn")
        if event_type == "thread.started":
            identifier = event.get("thread_id")
            if thread_id is not None or not isinstance(identifier, str) or not identifier.strip():
                raise PilotError(f"{stage} emitted an invalid or duplicate thread start")
            thread_id = identifier
        elif event_type == "turn.started":
            if thread_id is None or started:
                raise PilotError(f"{stage} emitted a turn start without exactly one thread")
            started = True
        elif event_type.startswith("item.") or event_type == "turn.completed":
            if not started:
                # Codex reports the warning for the configured preview flags before turn.started.
                item = event.get("item")
                if (thread_id and event_type == "item.completed" and isinstance(item, dict)
                        and item.get("type") == "error" and isinstance(item.get("message"), str)
                        and item["message"].startswith("Under-development features enabled: ")):
                    continue
                raise PilotError(f"{stage} emitted turn work without a turn start")
        if event_type == "turn.completed":
            if pending_commands:
                raise PilotError(f"{stage} completed a turn with unfinished command records")
            if not isinstance(answer, str) or not answer.strip():
                raise PilotError(f"{stage} completed a turn without a final answer")
            completed = True
        elif event_type in {"item.started", "item.completed"}:
            item = event.get("item")
            if not isinstance(item, dict):
                raise PilotError(f"{stage} emitted an invalid item")
            if event_type == "item.started":
                if item.get("type") == "command_execution":
                    identifier = item.get("id")
                    if not isinstance(identifier, str) or not identifier or identifier in pending_commands:
                        raise PilotError(f"{stage} emitted an invalid command start")
                    pending_commands.add(identifier)
                continue
            if item.get("type") == "agent_message":
                answer = item.get("text")
                if not isinstance(answer, str):
                    raise PilotError(f"{stage} emitted an invalid agent message")
            elif item.get("type") == "command_execution":
                if (not isinstance(item.get("id"), str) or not item["id"]
                        or not isinstance(item.get("command"), str) or not item["command"].strip()
                        or not isinstance(item.get("aggregated_output"), str)
                        or item.get("status") not in ("completed", "failed", "declined")
                        or "exit_code" not in item
                        or (type(item["exit_code"]) is not int and item.get("exit_code") is not None)
                        or (item["status"] == "completed" and item["exit_code"] != 0)):
                    raise PilotError(f"{stage} emitted an invalid completed command")
                pending_commands.discard(item["id"])
                commands.append(item)
                answer = None
    if not completed:
        raise PilotError(f"{stage} did not produce one completed turn with a final answer")
    return answer, commands, thread_id


CODEX_FEATURES = ["--disable", "plugins", "--enable", "skip_host_skill_discovery",
                  "--enable", "omit_skill_descriptions", "--disable", "multi_agent"]


def _sandbox_settings(binary: Path, cwd: Path, assets: Path | None) -> list[str]:
    filesystem = {":root": "deny", ":minimal": "read", str(binary): "read", str(cwd): "read"}
    if assets is not None:
        filesystem[str(assets)] = "read"
    # Codex parses CLI overrides as TOML. Quoted path keys are literal paths.
    permissions = ", ".join(f"{json.dumps(path)} = {json.dumps(access)}"
                            for path, access in filesystem.items())
    return [
        "-c", 'model_provider="openai"', "-c", 'approval_policy="never"',
        "-c", 'web_search="disabled"', "-c", "project_doc_max_bytes=0",
        "-c", 'shell_environment_policy.inherit="none"',
        # Keep the system Bubblewrap discoverable in the cleared shell environment.
        "-c", 'shell_environment_policy.set.PATH="/usr/bin:/bin"',
        "-c", 'default_permissions="iv_pilot"',
        "-c", f"permissions.iv_pilot.filesystem={{ {permissions} }}",
        "-c", "permissions.iv_pilot.network.enabled=false",
    ]


def _codex_session(binary: Path, cwd: Path, prompt: str, evidence: Path, stage: str,
                   *, assets: Path | None = None, schema: Path | None = None) -> tuple[str, list[dict], str]:
    argv = [
        str(binary), "exec", "--json", "--ephemeral", "--ignore-user-config",
        "--skip-git-repo-check", *CODEX_FEATURES, *_sandbox_settings(binary, cwd, assets),
    ]
    if schema is not None:
        argv.extend(("--output-schema", str(schema)))
    argv.extend(("--", prompt))
    _check_local_context()
    output = scorer.run_subprocess_grouped(argv, timeout=450, cwd=str(cwd))
    (evidence / f"{stage}.jsonl").write_text(output.stdout, encoding="utf-8")
    if output.returncode:
        raise PilotError(f"{stage} Codex CLI exited {output.returncode}. See {stage}.jsonl")
    return _read_trace(output.stdout, stage)


@contextmanager
def _answer_workspace(files: dict[str, bytes]):
    with tempfile.TemporaryDirectory(prefix="codex-iv-assets-") as directory:
        assets = Path(directory)
        for name in ASSETS:
            path = assets / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(files[f"assets/{name}"])
        with runner.case_workspace({}, asset_root=assets) as workspace:
            cwd = Path(workspace)
            if FROZEN_DATASET in files:
                (cwd / DATASET.name).write_bytes(files[FROZEN_DATASET])
            yield cwd, assets


def _offline_codex(binary: Path, cwd: Path, profile: Path, args: list[str]):
    # The login check and prompt preview need no provider requests.
    return scorer.run_subprocess_grouped([
        "/usr/bin/bwrap", "--die-with-parent", "--unshare-net", "--ro-bind", "/", "/",
        "--proc", "/proc", "--dev-bind", "/dev", "/dev", "--bind", "/tmp", "/tmp",
        "--bind", str(profile), str(profile), "--chdir", str(cwd), "--", str(binary), *args,
    ], timeout=75, cwd=str(cwd))


def _preflight_workspace(binary, cwd, profile, sentinel, prompt, staged_files, *, assets=None):
    settings = _sandbox_settings(binary, cwd, assets)
    preview = _offline_codex(binary, cwd, profile, [
        "debug", "prompt-input", *CODEX_FEATURES, *settings, "--", prompt,
    ])
    if preview.returncode:
        raise PilotError(f"Offline prompt preview failed: {preview.stderr.strip()}")
    visible = json.dumps(json.loads(preview.stdout), ensure_ascii=False)
    embedded = json.dumps(prompt, ensure_ascii=False)[1:-1]
    if embedded not in visible or "# AGENTS.md instructions" in visible.replace(embedded, "", 1):
        raise PilotError("Offline prompt preview did not match the approved context")

    fingerprints = []
    for name, content in staged_files.items():
        fingerprints.extend((name, hashlib.sha256(content).hexdigest()))
    dataset = DATASET.name if DATASET.name in staged_files else ""
    probe = scorer.run_subprocess_grouped([
        str(binary), "sandbox", "-P", "iv_pilot", "-C", str(cwd), *settings, "--",
        "/bin/sh", "-c", _SHELL_PREFLIGHT, "preflight", str(profile / "auth.json"), str(sentinel),
        dataset, *fingerprints,
    ], timeout=30, cwd=str(cwd))
    if probe.returncode:
        raise PilotError(f"Restricted shell preflight failed: {probe.stderr.strip()}")


_SHELL_PREFLIGHT = """
set -eu
test ! -r "$1"
test ! -r "$2"
test ! -w .
dataset=$3
shift 3
while [ "$#" -gt 0 ]; do
    test ! -w "$1"
    fingerprint=$(/usr/bin/sha256sum "$1")
    test "${fingerprint%% *}" = "$2"
    shift 2
done
if [ -n "$dataset" ]; then
    /usr/bin/python3 -B -c 'import csv, sys; assert list(csv.DictReader(open(sys.argv[1])))' "$dataset"
fi
"""


def _preflight(binary: Path, files: dict[str, bytes], profile: Path) -> None:
    user_config = profile / "config.toml"
    if user_config.exists() and user_config.read_text(encoding="utf-8").strip():
        raise PilotError("Use an isolated Codex home without user configuration for preview and execution")
    with tempfile.TemporaryDirectory(prefix="codex-iv-preflight-") as directory:
        root = Path(directory)
        status = _offline_codex(binary, root, profile, [
            "login", "-c", 'cli_auth_credentials_store="file"', "status",
        ])
        if status.returncode or "Logged in using ChatGPT" not in status.stdout + status.stderr:
            raise PilotError("The isolated Codex home must be signed in with ChatGPT")
        sentinel = root / "outside.txt"
        sentinel.write_text("outside the pilot workspace", encoding="utf-8")
        answer_files = {name.removeprefix("assets/"): data for name, data in files.items()
                        if name.startswith("assets/")}
        with _answer_workspace(files) as (workspace, assets):
            _preflight_workspace(binary, workspace, profile, sentinel,
                                 files["answer_prompt.txt"].decode(), answer_files, assets=assets)
        judge = root / "judge"
        judge.mkdir()
        (judge / "judge_schema.json").write_bytes(files["judge_schema.json"])
        _preflight_workspace(binary, judge, profile, sentinel,
                             files["judge_prompt_template.txt"].decode(),
                             {"judge_schema.json": files["judge_schema.json"]})


def _reference_estimates(data: bytes) -> dict[str, float]:
    rows = list(csv.DictReader(StringIO(data.decode())))
    instrument = [float(row["draft_number"]) for row in rows]
    mean = math.fsum(instrument) / len(rows)
    centered = [value - mean for value in instrument]
    variance = math.fsum(value * value for value in centered)
    first = math.fsum(value * float(row["served"]) for value, row in zip(centered, rows)) / variance
    reduced = math.fsum(value * float(row["earnings"]) for value, row in zip(centered, rows)) / variance
    return {"ROWS": len(rows), "FIRST_STAGE": first, "REDUCED_FORM": reduced, "IV_2SLS": reduced / first}


def _tool_evidence(files: dict[str, bytes], commands: list[dict]) -> dict[str, str]:
    def status(needle, verifies, *, path=""):
        matches = [item for item in commands if needle in item["command"] and path in item["command"]]
        if any(item["exit_code"] == 0 and verifies(item["aggregated_output"]) for item in matches):
            return "verified"
        return "failed" if matches else "absent"

    template = "templates/python/iv.md"
    preflight = "references/preflight.md"
    observations = {
        "template_discovery": status("/usr/bin/rg --files -g iv.md templates",
                                     lambda output: template in output.splitlines()),
        "template_read": status(f"/usr/bin/cat {template}",
                                 lambda output: output.strip() == files[f"assets/{template}"].decode().strip()),
        "preflight_read": status(f"/usr/bin/cat {preflight}",
                                  lambda output: output.strip() == files[f"assets/{preflight}"].decode().strip()),
    }
    if FROZEN_DATASET in files:
        expected = _reference_estimates(files[FROZEN_DATASET])

        def verifies_estimates(output):
            values = {}
            for line in output.splitlines():
                key, _, value = line.partition("=")
                if key in expected:
                    if key in values:
                        return False
                    values[key] = value
            try:
                return (float(values["ROWS"]) == expected["ROWS"]
                        and all(math.isclose(float(values[key]), expected[key], rel_tol=1e-8, abs_tol=1e-8)
                                for key in ("FIRST_STAGE", "REDUCED_FORM", "IV_2SLS")))
            except (KeyError, ValueError):
                return False

        observations["analysis_execution"] = status("/usr/bin/python3 -B -", verifies_estimates, path=DATASET.name)
    return observations


def _approved_case(files: dict[str, bytes]) -> dict:
    case = json.loads(files["case.json"])
    if _judge_preview(case) != files["judge_prompt_template.txt"].decode():
        raise PilotError("The current grader no longer renders the approved judge prompt")
    return case


def run(bundle: Path, approved_manifest: str, binary: Path) -> dict:
    """Run the two pilot sessions after verifying their narrowly approved inputs."""
    bundle = bundle.resolve()
    binary = binary.resolve(strict=True)
    files = _read_bundle(bundle, approved_manifest)
    case = _approved_case(files)
    template = files["judge_prompt_template.txt"].decode()
    evidence = bundle / "run"
    if evidence.exists():
        raise PilotError("The approved bundle already has run evidence")
    _preflight(binary, files, _check_local_context())
    evidence.mkdir(mode=0o700)
    harness_paths = [Path(__file__), Path(runner.__file__), Path(scorer.__file__)]
    harness_sha256 = {path.name: _sha256(path) for path in harness_paths}

    version = scorer.run_subprocess_grouped([str(binary), "--version"], timeout=10)
    if version.returncode:
        raise PilotError(f"Codex version check exited {version.returncode}")
    (evidence / "codex-version.txt").write_text(version.stdout, encoding="utf-8")

    with _answer_workspace(files) as (workspace, assets):
        answer, commands, answer_thread = _codex_session(
            binary, workspace, files["answer_prompt.txt"].decode(), evidence, "answer", assets=assets,
        )
    (evidence / "answer.txt").write_text(answer, encoding="utf-8")
    tool_evidence = _tool_evidence(files, commands)
    judge_thread = None

    def judge(prompt, count, config, debug, *, label):
        nonlocal judge_thread
        if prompt != template.replace(ANSWER_PLACEHOLDER, answer, 1):
            raise PilotError("The rendered judge prompt differs from the approved template")
        (evidence / "judge_prompt.txt").write_text(prompt, encoding="utf-8")
        with tempfile.TemporaryDirectory(prefix="codex-iv-judge-") as directory:
            schema = Path(directory) / "judge_schema.json"
            schema.write_bytes(files["judge_schema.json"])
            response, _, judge_thread = _codex_session(
                binary, Path(directory), prompt, evidence, "judge", schema=schema,
            )
        if judge_thread == answer_thread:
            raise PilotError("Judge reused the answer thread")
        payload = json.loads(response)
        if not isinstance(payload, dict) or set(payload) != {"answers"}:
            raise PilotError(f"{label}: expected a JSON object containing only answers")
        answers = payload["answers"]
        if not isinstance(answers, list) or len(answers) != count or any(type(a) is not bool for a in answers):
            raise PilotError(f"{label}: expected exactly {count} JSON booleans")
        return answers

    scores = scorer._judge_l4(answer, case, judge=judge)
    if {path.name: _sha256(path) for path in harness_paths} != harness_sha256:
        raise PilotError("The pilot harness changed during execution")
    result = {
        "case": CASE_PATH.stem,
        "backend": "codex-cli",
        "manifest_sha256": approved_manifest,
        "codex_version": version.stdout.strip(),
        "harness_sha256": harness_sha256,
        "thread_ids": {"answer": answer_thread, "judge": judge_thread},
        "answer_commands": commands,
        "tool_evidence": tool_evidence,
        "scores": scores,
    }
    _write_json(evidence / "result.json", result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    methods = parser.add_subparsers(dest="action", required=True)
    freeze = methods.add_parser("prepare", help="freeze and review inputs without model calls")
    freeze.add_argument("bundle", type=Path)
    freeze.add_argument("--execute-analysis", action="store_true", help="stage the full IV fixture")
    preflight = methods.add_parser("preflight", help="check the exact bundle without model calls")
    execute = methods.add_parser("run", help="run one answer and one judge after payload approval")
    for command in (preflight, execute):
        command.add_argument("bundle", type=Path)
        command.add_argument("--approved-manifest", required=True, help="SHA-256 of approved manifest.json")
        command.add_argument("--codex-bin", required=True, type=Path, help="path to the installed Codex binary")
    args = parser.parse_args(argv)
    try:
        if args.action == "prepare":
            print(prepare(args.bundle, execute_analysis=args.execute_analysis))
        elif args.action == "preflight":
            files = _read_bundle(args.bundle.resolve(), args.approved_manifest)
            _approved_case(files)
            _preflight(args.codex_bin.resolve(strict=True), files, _check_local_context())
            print("Offline preflight passed for both Codex sessions")
        else:
            run(args.bundle, args.approved_manifest, args.codex_bin)
            print(args.bundle / "run" / "result.json")
    except (OSError, ValueError, PilotError, subprocess.TimeoutExpired) as error:
        print(f"Codex pilot: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
