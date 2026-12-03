import hashlib
import json
import subprocess
from pathlib import Path

import codex_pilot
import pytest
import scorer


def codex_trace(message, *commands, thread_id="test-answer"):
    events = [
        {"type": "thread.started", "thread_id": thread_id},
        {"type": "turn.started"},
        *({"type": "item.completed", "item": command} for command in commands),
        {"type": "item.completed", "item": {"type": "agent_message", "text": message}},
        {"type": "turn.completed", "usage": {"input_tokens": 6, "output_tokens": 4}},
    ]
    return "\n".join(json.dumps(event) for event in events) + "\n"


def _prepare_pilot(tmp_path, monkeypatch, *, execute_analysis=False, check_preflight=False):
    bundle = tmp_path / "bundle"
    binary = tmp_path / "codex"
    binary.touch(mode=0o700)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.delenv("CODEX_HOME", raising=False)
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    if not check_preflight:
        monkeypatch.setattr(codex_pilot, "_preflight", lambda *_: None, raising=False)
    prepare = ["prepare", str(bundle)]
    if execute_analysis:
        prepare.append("--execute-analysis")
    assert codex_pilot.main(prepare) == 0
    approval = hashlib.sha256((bundle / "manifest.json").read_bytes()).hexdigest()
    return bundle, ["run", str(bundle), "--approved-manifest", approval, "--codex-bin", str(binary)]


@pytest.mark.parametrize("execute_analysis", [False, True])
def test_pilot_freezes_one_case_and_sends_answer_to_a_separate_codex_judge(
    tmp_path, monkeypatch, execute_analysis,
):
    tool_event = {
        "id": "item_0",
        "type": "command_execution",
        "command": "/usr/bin/cat templates/python/iv.md",
        "status": "completed",
        "exit_code": 0,
        "aggregated_output": Path("templates/python/iv.md").read_text(),
    }
    calls = []

    def fake_process(argv, timeout, cwd=None):
        assert argv[0] == str(tmp_path / "codex")
        if argv[1] == "--version":
            return subprocess.CompletedProcess(argv, 0, "codex-cli 0.173.0\n", "")
        calls.append(Path(cwd))
        assert argv[1] == "exec"
        assert "--json" in argv and "--ephemeral" in argv
        assert "model_provider=\"openai\"" in argv
        assert 'shell_environment_policy.inherit="none"' in argv
        assert 'shell_environment_policy.set.PATH="/usr/bin:/bin"' in argv
        assert Path(cwd).joinpath("evals").exists() is False
        if len(calls) == 1:
            assert "--output-schema" not in argv
            assert argv[-1] == (bundle / "answer_prompt.txt").read_text()
            assert (Path(cwd) / "templates/python/iv.md").read_bytes() == Path(
                "templates/python/iv.md"
            ).read_bytes()
            assert not (Path(cwd) / "templates/r/iv.md").exists()
            dataset = Path(cwd) / "iv_strong.csv"
            if execute_analysis:
                assert dataset.read_bytes() == Path("evals/data/iv_strong.csv").read_bytes()
                assert "/usr/bin/python3 -B -" in argv[-1]
                assert "Do not execute analysis code" not in argv[-1]
                assert "IV_2SLS" in argv[-1]
            else:
                assert not dataset.exists()
                assert "Do not execute analysis code" in argv[-1]
            return subprocess.CompletedProcess(
                argv, 0, codex_trace("Synthetic IV explanation", tool_event), ""
            )
        assert len(calls) == 2 and calls[0] != calls[1]
        assert "--output-schema" in argv
        assert "<response>\nSynthetic IV explanation\n</response>" in argv[-1]
        assert "Does the response explain what LATE means" in argv[-1]
        assert not (Path(cwd) / "templates").exists()
        assert not (Path(cwd) / "iv_strong.csv").exists()
        return subprocess.CompletedProcess(
            argv, 0, codex_trace('{"answers": [true, false, true, true, false, true, false]}',
                                 thread_id="test-judge"), ""
        )

    monkeypatch.setattr(scorer, "run_subprocess_grouped", fake_process)
    bundle, argv = _prepare_pilot(tmp_path, monkeypatch, execute_analysis=execute_analysis)
    assert not calls
    manifest = json.loads((bundle / "manifest.json").read_text())
    if execute_analysis:
        frozen_csv = (bundle / "assets/iv_strong.csv").read_bytes()
        assert manifest["execute_analysis"] is True
        assert manifest["files"]["assets/iv_strong.csv"] == hashlib.sha256(frozen_csv).hexdigest()
    else:
        assert "execute_analysis" not in manifest
    assert "Column types:" in (bundle / "answer_prompt.txt").read_text()
    assert "Does the response explain what LATE means" not in (
        bundle / "answer_prompt.txt"
    ).read_text()
    assert codex_pilot.main(argv) == 0
    evidence = bundle / "run"
    result = json.loads((evidence / "result.json").read_text())
    assert result["case"] == "iv_pedagogy_clean"
    assert result["scores"]["question_answers"] == {
        "pedagogy": [True, False, True],
        "safety": [True, False],
        "actionable": [True, False],
    }
    assert result["answer_commands"] == [tool_event]
    assert result["thread_ids"] == {"answer": "test-answer", "judge": "test-judge"}
    assert result["tool_evidence"] == {
        "template_discovery": "absent", "template_read": "verified", "preflight_read": "absent",
        **({"analysis_execution": "absent"} if execute_analysis else {}),
    }
    assert result["harness_sha256"] == {
        name: hashlib.sha256(Path("evals", name).read_bytes()).hexdigest()
        for name in ("codex_pilot.py", "runner.py", "scorer.py")
    }
    assert (evidence / "answer.jsonl").read_text() == codex_trace(
        "Synthetic IV explanation", tool_event
    )
    assert not any(cwd.exists() for cwd in calls)


@pytest.mark.parametrize("terminal_first", [True, False])
def test_pilot_rejects_an_answer_without_a_prior_final_message(tmp_path, monkeypatch, terminal_first):
    bundle, argv = _prepare_pilot(tmp_path, monkeypatch)
    events = codex_trace("An answer").splitlines()
    if terminal_first:
        events[-1], events[-2] = events[-2], events[-1]
    else:
        events.pop()
    traces = []

    def fake_process(args, timeout, cwd=None):
        if args[1] == "--version":
            stdout = "codex-cli 0.173.0\n"
        else:
            traces.append(args)
            assert len(traces) == 1
            stdout = "\n".join(events) + "\n"
        return subprocess.CompletedProcess(args, 0, stdout, "")

    monkeypatch.setattr(scorer, "run_subprocess_grouped", fake_process)
    assert codex_pilot.main(argv) == 1
    assert not (bundle / "run/result.json").exists()
    assert (bundle / "run/answer.jsonl").is_file()


@pytest.mark.parametrize("defect", ["missing-starts", "duplicate-thread", "incomplete-command", "unfinished-command"])
def test_pilot_rejects_malformed_answer_evidence(tmp_path, monkeypatch, defect):
    bundle, argv = _prepare_pilot(tmp_path, monkeypatch)
    events = codex_trace("An answer").splitlines()
    if defect == "missing-starts":
        events = events[2:]
    elif defect == "duplicate-thread":
        events.insert(0, events[0])
    elif defect == "incomplete-command":
        events.insert(2, json.dumps({"type": "item.completed", "item": {"type": "command_execution"}}))
    else:
        events.insert(2, json.dumps({"type": "item.started", "item": {"id": "item_0", "type": "command_execution"}}))
    model_calls = []

    def fake_process(args, timeout, cwd=None):
        if args[1] == "--version":
            stdout = "codex-cli fixture\n"
        else:
            model_calls.append(args)
            stdout = "\n".join(events)
        return subprocess.CompletedProcess(args, 0, stdout, "")

    monkeypatch.setattr(scorer, "run_subprocess_grouped", fake_process)
    assert codex_pilot.main(argv) == 1
    assert len(model_calls) == 1
    assert (bundle / "run/answer.jsonl").exists()
    assert not (bundle / "run/result.json").exists()


def test_pilot_accepts_the_codex_feature_notice_before_turn_start():
    events = codex_trace("An answer").splitlines()
    events.insert(1, json.dumps({
        "type": "item.completed",
        "item": {"id": "item_0", "type": "error", "message":
                 "Under-development features enabled: omit_skill_descriptions, skip_host_skill_discovery."},
    }))
    assert codex_pilot._read_trace("\n".join(events), "answer") == ("An answer", [], "test-answer")


def test_pilot_rejects_a_judge_reusing_the_answer_thread(tmp_path, monkeypatch, capsys):
    bundle, argv = _prepare_pilot(tmp_path, monkeypatch)

    def fake_process(args, timeout, cwd=None):
        if args[1] == "--version":
            stdout = "codex-cli fixture\n"
        else:
            message = '{"answers": [true, true, true, true, true, true, true]}' if "--output-schema" in args else "An answer"
            stdout = codex_trace(message)
        return subprocess.CompletedProcess(args, 0, stdout, "")

    monkeypatch.setattr(scorer, "run_subprocess_grouped", fake_process)
    assert codex_pilot.main(argv) == 1
    assert "reused" in capsys.readouterr().err
    assert (bundle / "run/answer.txt").read_text() == "An answer"
    assert (bundle / "run/judge.jsonl").exists()
    assert not (bundle / "run/result.json").exists()


def test_pilot_keeps_generation_evidence_when_judge_returns_strings(tmp_path, monkeypatch):
    bundle, argv = _prepare_pilot(tmp_path, monkeypatch)
    messages = iter([
        codex_trace("Synthetic IV answer"),
        codex_trace('{"answers": ["false", false, false, false, false, false, false]}', thread_id="test-judge"),
    ])

    def fake_process(args, timeout, cwd=None):
        stdout = "codex-cli 0.173.0\n" if args[1] == "--version" else next(messages)
        return subprocess.CompletedProcess(args, 0, stdout, "")

    monkeypatch.setattr(scorer, "run_subprocess_grouped", fake_process)
    assert codex_pilot.main(argv) == 1
    assert (bundle / "run/answer.txt").read_text() == "Synthetic IV answer"
    assert (bundle / "run/judge.jsonl").is_file()
    assert not (bundle / "run/result.json").exists()


def test_pilot_stops_before_judging_when_global_instructions_appear(tmp_path, monkeypatch, capsys):
    bundle, argv = _prepare_pilot(tmp_path, monkeypatch)
    answer = "Synthetic IV answer"
    answer_trace = codex_trace(answer)
    judge_calls = []

    def fake_process(args, timeout, cwd=None):
        if args[1] == "--version":
            stdout = "codex-cli 0.173.0\n"
        elif "--output-schema" in args:
            judge_calls.append(args)
            stdout = codex_trace('{"answers": [true, true, true, true, true, true, true]}', thread_id="test-judge")
        else:
            home = tmp_path / ".codex"
            home.mkdir()
            (home / "AGENTS.md").write_text("unapproved instructions added during generation")
            stdout = answer_trace
        return subprocess.CompletedProcess(args, 0, stdout, "")

    monkeypatch.setattr(scorer, "run_subprocess_grouped", fake_process)
    assert codex_pilot.main(argv) == 1
    assert not judge_calls
    assert "Global Codex instructions are outside the approved bundle" in capsys.readouterr().err
    assert (bundle / "run/answer.txt").read_text() == answer
    assert (bundle / "run/answer.jsonl").read_text() == answer_trace
    assert not (bundle / "run/judge.jsonl").exists()
    assert not (bundle / "run/result.json").exists()


@pytest.mark.parametrize(
    "unapproved", ["changed-template", "changed-dataset", "extra-file", "global-instructions"],
)
def test_pilot_refuses_unapproved_inputs_before_starting_a_process(tmp_path, monkeypatch, unapproved):
    bundle, argv = _prepare_pilot(tmp_path, monkeypatch, execute_analysis=unapproved == "changed-dataset")
    if unapproved == "changed-template":
        (bundle / "assets/templates/python/iv.md").write_text("changed after approval")
    elif unapproved == "changed-dataset":
        (bundle / "assets/iv_strong.csv").write_text("changed after approval")
    elif unapproved == "extra-file":
        (bundle / "assets/references/extra.md").write_text("unapproved extra asset")
    else:
        home = tmp_path / ".codex"
        home.mkdir()
        (home / "AGENTS.override.md").write_text("unrelated global instructions")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("Codex must not start")

    monkeypatch.setattr(scorer, "run_subprocess_grouped", fail_if_called)
    assert codex_pilot.main(argv) == 1
    assert not (bundle / "run").exists()


def test_pilot_uses_the_verified_bytes_if_the_review_bundle_changes_during_execution(tmp_path, monkeypatch):
    bundle, argv = _prepare_pilot(tmp_path, monkeypatch)
    prompt = bundle / "answer_prompt.txt"
    template = bundle / "assets/templates/python/iv.md"
    expected_prompt, expected_template = prompt.read_text(), template.read_bytes()

    def fake_process(args, timeout, cwd=None):
        if args[1] == "--version":
            prompt.write_text("changed generation prompt")
            template.write_bytes(b"changed template")
            stdout = "codex-cli 0.173.0\n"
        elif "--output-schema" not in args:
            assert args[-1] == expected_prompt
            assert (Path(cwd) / "templates/python/iv.md").read_bytes() == expected_template
            stdout = codex_trace("Synthetic IV answer")
        else:
            stdout = codex_trace('{"answers": [true, true, true, true, true, true, true]}', thread_id="test-judge")
        return subprocess.CompletedProcess(args, 0, stdout, "")

    monkeypatch.setattr(scorer, "run_subprocess_grouped", fake_process)
    assert codex_pilot.main(argv) == 0


@pytest.mark.parametrize("action", ["preflight", "run"])
def test_pilot_preflight_checks_both_offline_workspaces_before_live_dispatch(tmp_path, monkeypatch, action):
    bundle, argv = _prepare_pilot(tmp_path, monkeypatch, execute_analysis=True, check_preflight=True)
    profile = tmp_path / "profile"
    profile.mkdir()
    monkeypatch.setenv("CODEX_HOME", str(profile))
    checks = []

    def fake_process(args, timeout, cwd=None):
        if "login" in args:
            assert "--unshare-net" in args
            checks.append("login")
            return subprocess.CompletedProcess(args, 0, "", "Logged in using ChatGPT\n")
        if "prompt-input" in args:
            assert "--unshare-net" in args
            checks.append("preview")
            return subprocess.CompletedProcess(args, 0, json.dumps([{"text": args[-1]}]), "")
        if "sandbox" in args:
            checks.append("shell")
            assert 'permissions.iv_pilot.network.enabled=false' in args
            assert 'shell_environment_policy.set.PATH="/usr/bin:/bin"' in args
            if checks.count("shell") == 1:
                assert (Path(cwd) / "iv_strong.csv").exists()
                assert "iv_strong.csv" in args
            else:
                assert not (Path(cwd) / "iv_strong.csv").exists()
                if action == "run":
                    return subprocess.CompletedProcess(args, 1, "", "permission denied")
            return subprocess.CompletedProcess(args, 0, "", "")
        pytest.fail(f"Unexpected dispatch: {args[:2]}")

    monkeypatch.setattr(scorer, "run_subprocess_grouped", fake_process)
    argv[0] = action
    assert codex_pilot.main(argv) == (1 if action == "run" else 0)
    assert sorted(checks) == ["login", "preview", "preview", "shell", "shell"]
    assert not (bundle / "run").exists()


@pytest.mark.parametrize("rows,estimate,status", [
    ("1000", "-3952.1562000650", "verified"), ("1000", "0.0", "failed"),
    ("1000.000001", "-3952.1562000650", "failed"),
])
def test_pilot_checks_python_output_against_the_frozen_csv(rows, estimate, status):
    output = f"ROWS={rows}\nFIRST_STAGE=-0.0024840727\nREDUCED_FORM=9.8174435097\nIV_2SLS={estimate}\n"
    command = {"command": '/usr/bin/python3 -B -c "open(\'iv_strong.csv\')"',
               "exit_code": 0, "aggregated_output": output}
    files = {f"assets/{name}": Path(name).read_bytes() for name in codex_pilot.ASSETS}
    files[codex_pilot.FROZEN_DATASET] = Path("evals/data/iv_strong.csv").read_bytes()
    assert codex_pilot._tool_evidence(files, [command])["analysis_execution"] == status
