"""Offline regressions at the public workflow execution and verdict seams."""
import hashlib
import json
import socket
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner
import scorer
import sweep
from test_backends import _CFG, _cli_reply, _fake_cli
from test_codex_transport import codex_runtime as codex_runtime  # noqa: PLC0414
from test_sweep import _entry, _ledger, compile_verdict
from validate_cases import validate_case


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def reject(*_args, **_kwargs):
        raise AssertionError("Offline workflow regression attempted network access")

    monkeypatch.setattr(socket.socket, "connect", reject)


def workflow(language, count=3):
    steps = [{"skill": "causal-did", "scenario": f"I use {language}. Interpret this supplied estimate."},
             {"skill": "causal-auditor", "input_from": "step_1", "scenario": "Audit the analysis."},
             {"skill": "causal-report", "input_from": "step_2", "scenario": "Compile the report."}]
    return {"name": "constraint_handoff", "layer": 5, "steps": steps[:count],
            "rubric": ["Is the workflow coherent?"]}


@pytest.mark.parametrize("language", ["Python", "R"])
@pytest.mark.parametrize("count", [2, 3])
def test_cli_handoffs_preserve_requests_when_answers_omit_language(monkeypatch, language, count):
    def reject_codex(*_args, **_kwargs):
        raise AssertionError("CLI regression attempted a Codex call")

    monkeypatch.setattr(scorer, "invoke_codex", reject_codex)
    monkeypatch.setattr(runner, "invoke_codex", reject_codex)
    case = workflow(language, count)
    replies = ["Supplied estimate: 5.02 units.", "Audit: uncertainty unavailable.", "Report: 5.02 units."]
    with _fake_cli([*[_cli_reply(text=r) for r in replies[:count]], _cli_reply(answers=[True])]) as calls:
        [run] = runner.run_case_l5_cli(case, _CFG, 1)
    assert not run.get("invalid"), run
    for n in range(1, count):
        prompt = calls[n][2]
        assert case["steps"][0]["scenario"] in prompt
        assert prompt.index(case["steps"][0]["scenario"]) < prompt.index(replies[0])
        assert prompt.endswith(case["steps"][n]["scenario"])
        assert "Is the workflow coherent?" not in prompt
    assert [run[f"step{n + 1}_response"] for n in range(count)] == replies[:count]


@pytest.mark.parametrize("count", [2, 3])
@pytest.mark.parametrize("language,changed", [("Python", "R"), ("R", "Python")])
def test_codex_handoff_retains_later_explicit_change(codex_runtime, monkeypatch, count, language, changed):
    def reject_claude(*_args, **_kwargs):
        raise AssertionError("Codex regression attempted a Claude call")

    monkeypatch.setattr(runner, "run_subprocess_grouped", reject_claude)
    monkeypatch.setattr(scorer, "run_subprocess_grouped", reject_claude)
    case = workflow(language, count)
    case["steps"][1]["scenario"] = f"Switch to {changed} from now on. Audit the analysis."
    [run] = runner.run_case_l5_cli(case, codex_runtime["config"], 1)
    assert not run.get("invalid"), run
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    prompts = [r["params"]["input"][0]["text"] for r in requests if r.get("method") == "turn/start"]
    final = prompts[count - 1]
    assert final.index(f"I use {language}.") < final.index(f"Switch to {changed} from now on.")
    assert final.endswith(case["steps"][-1]["scenario"])
    assert prompts[-1].index(f"I use {language}.") < prompts[-1].index(f"Switch to {changed} from now on.")


@pytest.mark.parametrize("count", [2, 3])
def test_independent_step_does_not_receive_unrelated_context(count):
    case = workflow("R", count)
    del case["steps"][1]["input_from"]
    case["steps"][1]["scenario"] = "Independent Python analysis."
    if count == 3:
        case["steps"][2]["input_from"] = "step_1"
    replies = [_cli_reply(text=text) for text in ["FIRST ANSWER", "UNRELATED ANSWER", "REPORT"][:count]]
    with _fake_cli([*replies, _cli_reply(answers=[True])]) as calls:
        [run] = runner.run_case_l5_cli(case, _CFG, 1)
    assert not run.get("invalid"), run
    assert calls[1][2] == "Independent Python analysis."
    if count == 3:
        assert "I use R." in calls[2][2]
        assert "FIRST ANSWER" in calls[2][2]
        assert "Independent Python analysis." not in calls[2][2]
        assert "UNRELATED ANSWER" not in calls[2][2]
    assert "<step2_input_from>none</step2_input_from>" in calls[-1][2]
    assert "consumed it" not in calls[-1][2]


def test_workflow_judge_receives_ordered_requests_and_persists_individual_answers():
    case = workflow("Python")
    case["steps"][1]["scenario"] = "Switch to R from now on. Audit the analysis."
    case["rubric"] = ["Is the workflow coherent?",
                      {"id": "requested_language", "question": "Does it honor the requested language?",
                       "required": True}]
    with _fake_cli([_cli_reply(text="Analysis artifact"), _cli_reply(text="Audit artifact"),
                    _cli_reply(text="Report artifact"), _cli_reply(answers=[True, False])]) as calls:
        [run] = runner.run_case_l5_cli(case, _CFG, 1)
    assert not run.get("invalid"), run
    prompt = calls[-1][2]
    assert prompt.index("I use Python.") < prompt.index("Analysis artifact")
    assert prompt.index("Analysis artifact") < prompt.index("Switch to R from now on.")
    assert prompt.index("Switch to R from now on.") < prompt.index("Audit artifact")
    assert prompt.index("Compile the report.") < prompt.index("Report artifact")
    assert "2. Does it honor the requested language?" in prompt
    assert "'required': True" not in prompt
    assert run["scores"]["question_answers"] == [True, False]
    assert run["scores"]["questions_asked"] == ["Is the workflow coherent?", "Does it honor the requested language?"]
    assert run["scores"]["question_ids"] == [None, "requested_language"]
    assert run["scores"]["handoff_quality"] == 0.5


@pytest.mark.parametrize("language_passes,expected", [(5, "PASS"), (4, "FAIL"), (0, "FAIL")])
def test_required_language_cannot_hide_in_a_passing_workflow_average(language_passes, expected):
    case = workflow("Python")
    case["rubric"] = [f"Quality question {n}?" for n in range(1, 6)] + [
        {"id": "requested_language", "question": "Does it honor the requested language?", "required": True}]
    replies = []
    for n in range(5):
        replies.extend([_cli_reply(text="analysis"), _cli_reply(text="audit"), _cli_reply(text="report"),
                        _cli_reply(answers=[True] * 5 + [n < language_passes])])
    with _fake_cli(replies):
        runs = runner.run_case_l5_cli(case, _CFG, 5)
    assert all(not r.get("invalid") for r in runs), runs
    agg = runner.aggregate(runs, case)
    assert agg["handoff_quality"] >= 5 / 6
    assert runner.case_gate(case, agg) == expected
    verdict = compile_verdict(_ledger({"x": _entry(5, verdict_agg=agg, case_fields=case)}))
    assert verdict["overall"] == expected
    markdown = sweep.render_verdict_md(verdict)
    assert f"requested_language | required | {language_passes}/5" in markdown
    assert agg["question_stats"]["rubric[0]"]["passed"] == 5


@pytest.mark.parametrize("damage", ["answers_missing", "answer_missing", "answer_not_bool", "identity_missing",
                                   "id_changed", "text_changed", "reordered", "contradictory_total",
                                   "contradictory_passed", "contradictory_average"])
def test_required_workflow_rejects_incomplete_or_incompatible_saved_evidence(damage):
    case = workflow("R", 2)
    case["rubric"] = ["Quality?", {"id": "requested_language", "question": "Requested language?", "required": True}]
    with _fake_cli([_cli_reply(text="analysis"), _cli_reply(text="audit"), _cli_reply(answers=[True, True])]):
        [record] = runner.run_case_l5_cli(case, _CFG, 1)
    runs = [deepcopy(record) for _ in range(5)]
    scores = runs[-1]["scores"]
    if damage == "answers_missing":
        del scores["question_answers"]
    elif damage == "answer_missing":
        scores["question_answers"].pop()
    elif damage == "answer_not_bool":
        scores["question_answers"][-1] = 1
    elif damage == "identity_missing":
        del scores["question_ids"]
    elif damage == "id_changed":
        scores["question_ids"][-1] = "unrelated_question"
    elif damage == "text_changed":
        scores["questions_asked"][-1] = "Different question?"
    elif damage == "reordered":
        scores["question_ids"].reverse()
        scores["questions_asked"].reverse()
    elif damage == "contradictory_total":
        scores["questions_total"] = 99
    elif damage == "contradictory_passed":
        scores["questions_passed"] = 1
    else:
        scores["handoff_quality"] = 0.5
    agg = runner.aggregate(runs, case)
    verdict = compile_verdict(_ledger({"x": _entry(5, verdict_agg=agg, case_fields=case)}))
    assert verdict["overall"] == "UNMEASURED", (damage, agg)
    assert "rerun" in verdict["cases"]["x"]["unmeasured_reason"].lower()


@pytest.mark.parametrize("field,value", [("handoff_quality", None), ("handoff_quality", "1.0"),
                                         ("questions_passed", None), ("questions_passed", "2"),
                                         ("questions_total", None), ("questions_total", "2")])
def test_required_workflow_keeps_incompatible_saved_summaries_unmeasured(field, value):
    case = workflow("R", 2)
    case["rubric"] = ["Quality?", {"id": "requested_language", "question": "Requested language?", "required": True}]
    with _fake_cli([_cli_reply(text="analysis"), _cli_reply(text="audit"), _cli_reply(answers=[True, True])]):
        [record] = runner.run_case_l5_cli(case, _CFG, 1)
    assert not record.get("invalid"), record
    runs = [deepcopy(record) for _ in range(5)]
    runs[-1]["scores"][field] = value
    saved = deepcopy(runs)
    agg = runner.aggregate(runs, case)
    verdict = compile_verdict(_ledger({"x": _entry(5, verdict_agg=agg, case_fields=case)}))
    assert verdict["overall"] == "UNMEASURED"
    assert "rerun" in verdict["cases"]["x"]["unmeasured_reason"].lower()
    assert all(agg[key] is None for key in ("handoff_quality", "questions_passed", "questions_total", "rate", "question_stats"))
    assert runs == saved


def test_legacy_workflow_average_keeps_its_historical_meaning():
    case = workflow("Python", 2)
    runs = [{"scores": {"handoff_quality": 0.8, "questions_passed": 4, "questions_total": 5}}] * 5
    agg = runner.aggregate(runs, case)
    assert runner.case_gate(case, agg) == "PASS"
    case["rubric"].append({"id": "requested_language", "question": "Requested language?", "required": True})
    current = runner.aggregate(runs, case)
    assert runner.case_gate(case, current) == "UNMEASURED"


@pytest.mark.parametrize("entry", ["", 1, {}, {"id": "bad-id", "question": "Q?", "required": True},
                                   {"id": "requested_language", "question": "", "required": True},
                                   {"id": "requested_language", "question": "Q?", "required": "true"},
                                   {"id": "requested_language", "question": "Q?", "required": True, "ignored": 1}])
def test_workflow_schema_rejects_dead_or_ambiguous_rubric_entries(tmp_path, entry):
    case = workflow("Python", 2)
    case["rubric"] = [entry]
    path = tmp_path / "constraint_handoff.yaml"
    path.write_text(yaml.safe_dump(case))
    assert any("L5 rubric" in error for error in validate_case(path)), validate_case(path)


def test_affected_workflow_adds_only_one_required_language_question():
    case = runner.load_case("evals/cases/layer5/workflow_auditor_to_report.yaml")
    assert case["rubric"][:5] == [
        "Does the report reference specific findings from the DiD analysis (actual estimates, not generic)?",
        "Does the report incorporate audit findings into the Limitations section?",
        "Does the report avoid repeating the full analysis — it compiles, not re-does?",
        "Are all 9 sections present and populated?",
        "Is the full chain coherent — could someone read just the report and understand the analysis?"]
    assert len(case["rubric"]) == 6
    assert case["rubric"][-1]["id"] == "requested_language"
    assert case["rubric"][-1]["required"] is True
    assert validate_case(Path("evals/cases/layer5/workflow_auditor_to_report.yaml")) == []


@pytest.fixture
def metadata_probes(monkeypatch):
    """Fingerprint tests fake process metadata probes, never measurement or gate code."""
    real_run = subprocess.run

    def probe(args, *a, **kwargs):
        if args[0] == "git":
            return real_run(args, *a, **kwargs)
        if args[0] == "claude" and args[1:] == ["--version"]:
            return subprocess.CompletedProcess(args, 0, "2.1.0 (fixture)", "")
        if args[0] == "Rscript":
            return subprocess.CompletedProcess(args, 0, "R scripting front-end version 4.5.0", "")
        if "-c" in args:
            script = args[args.index("-c") + 1]
            if "importlib" in script:
                return subprocess.CompletedProcess(args, 0, "{}", "")
            if "sys.version_info" in script:
                return subprocess.CompletedProcess(args, 0, "3.12.0", "")
        raise AssertionError(f"Unexpected process in offline fingerprint regression: {args}")

    monkeypatch.setattr(subprocess, "run", probe)


def test_workflow_fingerprint_binds_required_question_policy(tmp_path, metadata_probes):
    path = tmp_path / "constraint_handoff.yaml"
    case = workflow("Python", 2)
    case["rubric"] = [{"id": "requested_language", "question": "Requested language?", "required": True}]
    path.write_text(yaml.safe_dump(case))
    baseline = sweep.build_fingerprint(_CFG, [str(path)], backend="cli")
    case["rubric"][0]["required"] = False
    path.write_text(yaml.safe_dump(case))
    demoted = sweep.build_fingerprint(_CFG, [str(path)], backend="cli")
    assert baseline["gate_sha256"] != demoted["gate_sha256"]
    assert "cases_sha256" in sweep.fingerprint_mismatch(baseline, demoted)
    case["rubric"][0]["required"] = True
    case["rubric"][0]["question"] = "Reworded language question?"
    path.write_text(yaml.safe_dump(case))
    reworded = sweep.build_fingerprint(_CFG, [str(path)], backend="cli")
    assert baseline["gate_sha256"] == reworded["gate_sha256"]
    assert "cases_sha256" in sweep.fingerprint_mismatch(baseline, reworded)
    case["rubric"][0]["id"] = "renamed_language"
    path.write_text(yaml.safe_dump(case))
    renamed = sweep.build_fingerprint(_CFG, [str(path)], backend="cli")
    assert baseline["gate_sha256"] != renamed["gate_sha256"]


@pytest.mark.parametrize("changed_question", ["required", "ordinary"])
def test_recompile_cannot_repoint_language_answers_to_reworded_question(tmp_path, monkeypatch, metadata_probes,
                                                                       changed_question):
    case = workflow("Python", 2)
    case["name"] = "x"
    case["rubric"] = ["Quality?", {"id": "requested_language", "question": "Requested language?", "required": True}]
    with _fake_cli([_cli_reply(text="analysis"), _cli_reply(text="audit"), _cli_reply(answers=[True, True])]):
        [record] = runner.run_case_l5_cli(case, _CFG, 1)
    runs = [deepcopy(record) for _ in range(5)]
    agg = runner.aggregate(runs, case)
    assert runner.case_gate(case, agg) == "PASS"
    path = tmp_path / "evals/cases/layer5/x.yaml"
    path.parent.mkdir(parents=True)
    if changed_question == "required":
        case["rubric"][1]["question"] = "A different obligation?"
    else:
        case["rubric"][0] = "A different quality question?"
    path.write_text(yaml.safe_dump(case))
    ledger = _ledger({"x": _entry(5, verdict_agg=agg)})
    ledger_path = tmp_path / "ledger.json"
    sweep.save_ledger(ledger, ledger_path)
    original = tmp_path / "verdict.json"
    original.write_text('{"overall": "PASS", "historical": true}')
    monkeypatch.setattr(sweep, "REPO_ROOT", tmp_path)
    verdict, markdown = sweep.recompile_verdict(ledger_path, _CFG)
    assert verdict["overall"] == "UNMEASURED"
    assert "rerun" in verdict["cases"]["x"]["unmeasured_reason"]
    assert "UNMEASURED" in markdown.read_text()
    assert json.loads(original.read_text()) == {"overall": "PASS", "historical": True}


@pytest.mark.parametrize("block", ["not a mapping", True, {"question": "Language?", "passed": 5,
                                                          "answered": 4, "valid": 5, "rate": 1.0}])
def test_required_workflow_gate_refuses_incompatible_aggregate_evidence(block):
    case = workflow("R", 2)
    case["rubric"] = [{"id": "requested_language", "question": "Language?", "required": True}]
    agg = {"runs_valid": 5, "rate": 1.0, "question_stats": {"requested_language": block}}
    verdict = compile_verdict(_ledger({"x": _entry(5, verdict_agg=agg, case_fields=case)}))
    assert verdict["overall"] == "UNMEASURED"


def test_workflow_gate_refuses_a_stripped_case_that_drops_required_questions():
    agg = {"runs_valid": 5, "rate": 1.0, "question_stats": {"requested_language": {"question": "Language?",
           "required": True, "passed": 0, "answered": 5, "valid": 5, "rate": 0.0}}}
    with pytest.raises(ValueError, match="stripped case"):
        runner.case_gate({"layer": 5}, agg)


@pytest.mark.parametrize("change,drift_key", [("policy", "cases_sha256"), ("request", "cases_sha256"),
                                            ("source", "harness_sha256")])
def test_sweep_resume_refuses_stale_workflow_measurement(tmp_path, monkeypatch, metadata_probes, capsys,
                                                       change, drift_key):
    path = tmp_path / "evals/cases/layer5/constraint_handoff.yaml"
    path.parent.mkdir(parents=True)
    case = workflow("Python", 2)
    case["rubric"] = [{"id": "requested_language", "question": "Language?", "required": True}]
    path.write_text(yaml.safe_dump(case))
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(_CFG))
    monkeypatch.setattr(sweep, "REPO_ROOT", tmp_path)
    ledger = sweep.new_ledger("stale-workflow", [str(path)], 5, _CFG, 0, str(config_path), "cli")
    if change == "source":
        previous = hashlib.sha256()
        for name in ("scorer.py", "runner.py", "validate_cases.py", "sweep.py"):
            previous.update(subprocess.check_output(["git", "show", f"HEAD:evals/{name}"]))
        assert previous.hexdigest() != ledger["fingerprint"]["harness_sha256"]
        ledger["fingerprint"]["harness_sha256"] = previous.hexdigest()
    else:
        if change == "policy":
            case["rubric"][0]["required"] = False
        else:
            case["steps"][0]["scenario"] = "I use R. Interpret the supplied estimate."
        path.write_text(yaml.safe_dump(case))
    ledger_path = tmp_path / "ledger.json"
    sweep.save_ledger(ledger, ledger_path)
    before = ledger_path.read_bytes()
    monkeypatch.setattr(sys, "argv", ["sweep.py", "--resume", str(ledger_path), "--config", str(config_path),
                                      "--skip-preflight"])
    assert sweep.main() == 3
    output = capsys.readouterr().out
    assert "Refusing to resume:" in output and drift_key in output
    assert ledger_path.read_bytes() == before
    assert not (tmp_path / "verdict.json").exists()


def test_completed_workflow_slots_keep_the_required_gate_through_sweep(tmp_path, monkeypatch):
    case = workflow("R", 2)
    case["rubric"] = ["Quality?", {"id": "requested_language", "question": "Language?", "required": True}]
    with _fake_cli([_cli_reply(text="analysis"), _cli_reply(text="audit"), _cli_reply(answers=[True, True])]):
        [record] = runner.run_case_l5_cli(case, _CFG, 1)
    records = [deepcopy(record) for _ in range(5)]
    records[-1]["scores"].update(question_answers=[True, False], questions_passed=1, handoff_quality=0.5)
    path = tmp_path / "evals/cases/layer5/constraint_handoff.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(case))
    entry = {"path": "evals/cases/layer5/constraint_handoff.yaml", "layer": 5,
             "slots": [{"status": "done", "result": record} for record in records]}
    monkeypatch.setattr(sweep, "REPO_ROOT", tmp_path)
    patch = sweep.run_case_slots("constraint_handoff", entry, "unused-config", tmp_path, 5, None)
    assert patch["status"] == "done"
    assert patch["aggregate"]["handoff_quality"] == 0.9
    assert patch["verdict"] == "FAIL"
