"""Verify subscription-backed evaluation through existing release interfaces."""
import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner
import scorer
import sweep
from test_codex_transport import codex_runtime as codex_runtime  # noqa: PLC0414 - pytest fixture re-export
from test_sweep import _ledger, compile_verdict


def test_missing_codex_is_named_before_any_provider_call(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    problems = sweep.backend_availability("codex-cli")
    assert problems and "codex" in " ".join(problems).lower()


def test_codex_generation_and_judging_use_the_subscription_transport(codex_runtime, monkeypatch):
    def reject_claude(*_args, **_kwargs):
        raise AssertionError("Codex configuration dispatched a Claude model call")

    monkeypatch.setattr(runner, "run_subprocess_grouped", reject_claude)
    monkeypatch.setattr(scorer, "run_subprocess_grouped", reject_claude)
    case = {"name": "subscription", "layer": 1, "skill": "causal-planner",
            "user_message": "Which method should I use?",
            "expected": {"rubric": ["Does it give useful guidance?"]}}
    records = runner.run_case_cli(case, codex_runtime["config"], 1)
    assert records[0].get("invalid") is None, records
    assert records[0]["response"] == "Synthetic response"
    assert records[0]["tokens"] == {"input": 12, "output": 7}
    calls = records[0]["codex_calls"]
    assert len(calls) == 2
    assert len({call["thread_id"] for call in calls}) == 2
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    starts = [item["params"] for item in requests if item.get("method") == "thread/start"]
    assert [[tool["name"] for tool in start["dynamicTools"]] for start in starts] == [["Read", "Glob", "Grep"], []]
    turns = [item["params"] for item in requests if item.get("method") == "turn/start"]
    assert "Synthetic response" in turns[1]["input"][0]["text"]
    assert turns[1]["outputSchema"]["properties"]["answers"]["minItems"] == 1


def _assert_workspaces_removed(requests, expected):
    paths = [Path(r["params"]["cwd"]) for r in requests if r.get("method") == "thread/start"]
    assert len(paths) == expected
    assert all(not path.exists() for path in paths)


@pytest.mark.parametrize("case_path,pattern,expected", [
    ("layer4/dag_pedagogy_messy", "**/plan.md", "[No matches.]"),
    ("layer2/audit_iv_exclusion", "**/plan.md", "[No matches.]"),
    ("layer2/report_partial_artifacts", "**/plan.md", "[No matches.]"),
    ("layer2/report_partial_artifacts", "**/implementation.md",
     "docs/causal-plans/2026-03-20-hiring-bias/implementation.md"),
    ("layer2/report_full_artifacts", "**/plan.md", "docs/causal-plans/2026-03-15-loyalty-program/plan.md"),
])
def test_codex_optional_plan_search(codex_runtime, case_path, pattern, expected):
    codex_runtime["scenario"].write_text(json.dumps({"kind": "plan_search", "pattern": pattern}))
    case = runner.load_case(f"evals/cases/{case_path}.yaml")
    record, = runner.run_case_cli(case, codex_runtime["config"], 1)
    assert "invalid" not in record, record.get("error")
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    replies = [item["result"] for item in requests if item.get("id") == 90]
    assert replies == [{"success": True, "contentItems": [{"type": "inputText", "text": expected}]}]
    assert len(record["codex_calls"]) == 2
    _assert_workspaces_removed(requests, 2)


def test_dag_first_response_teaches_both_effects_in_context(codex_runtime):
    case = runner.load_case("evals/cases/layer4/dag_pedagogy_messy.yaml")
    record, = runner.run_case_cli(case, codex_runtime["config"], 1)
    assert record.get("invalid") is None, record
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    generation = next(item["params"] for item in requests if item.get("method") == "thread/start")
    instructions = " ".join(generation["baseInstructions"].split())
    assert "explain both effects in the first response using the user's variables" in instructions
    assert "total effect includes all causal pathways, including those through the mediator" in instructions
    assert "direct effect relative to that mediator concerns pathways that bypass it" in instructions
    assert "let the mediator respond naturally" in instructions
    assert "In the total-effect explanation itself, name both routes" in instructions
    assert "through the mediator if causal and any routes outside it" in instructions
    assert "controlled direct effect, set the mediator to the same specified level in both scenarios" in instructions
    assert "controlling for the mediator can block part of the total effect" in instructions
    assert "adjustment alone does not establish a direct effect" in instructions


def test_frontdoor_instructions_distinguish_identification_from_linear_estimation(codex_runtime):
    case = runner.load_case("evals/cases/layer2/dag_frontdoor.yaml")
    record, = runner.run_case_cli(case, codex_runtime["config"], 1)
    assert "invalid" not in record, record
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    generation = next(r["params"] for r in requests if r.get("method") == "thread/start")
    instructions = " ".join(generation["baseInstructions"].split())
    assert "M intercepts every directed path from D to Y" in instructions
    assert "no open backdoor path from D to M" in instructions
    assert "Conditioning on D blocks every backdoor path from M to Y" in instructions
    assert "P(m | d)" in instructions and "P(y | m, d')" in instructions
    assert "D on M, then M on Y" not in instructions
    assert "skip the slope-product code" in instructions
    assert "explain how to standardize using Eq. 9" in instructions
    for language in ("python", "r"):
        template = Path(f"templates/{language}/dag.md").read_text().split("Front-Door Estimation")[1]
        assert "linear additive" in template
        assert "no open backdoor path from D to M" in template
        assert "M <- D <- U -> Y" in template


def test_frontdoor_judge_allows_indirect_affinity_and_keeps_required_floor(codex_runtime):
    case = runner.load_case("evals/cases/layer2/dag_frontdoor.yaml")
    record, = runner.run_case_cli(case, codex_runtime["config"], 1)
    assert "invalid" not in record, record
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    user, judge = [r["params"]["input"][0]["text"] for r in requests if r.get("method") == "turn/start"]
    assert "no direct effect on website visits" in " ".join(user.split())
    assert "every causal path from ad exposure to purchases" in judge
    assert "no direct effect on visits" in judge and "indirectly through ad exposure" in judge
    assert "unaffected by brand affinity" not in judge
    criterion = "complete_mediation_no_affinity_to_visits"
    config = runner.load_config("evals/config.release.yaml")
    runs = [deepcopy(record) for _ in range(5)]
    for i, run in enumerate(runs):
        run["scores"]["rubric_answers"][criterion] = i < 3
    assert runner.case_gate(case, runner.aggregate(runs, case), config["thresholds"]) == "FAIL"
    runs[3]["scores"]["rubric_answers"][criterion] = True
    assert runner.case_gate(case, runner.aggregate(runs, case), config["thresholds"]) == "PASS"


@pytest.mark.parametrize("index,criterion", [(0, "diagnose_comparison_support"), (1, "limit_rollout_claim")])
def test_did_first_reply_requires_diagnostics_and_supported_comparisons(codex_runtime, index, criterion):
    case = runner.load_case("evals/cases/layer4/did_pedagogy_messy.yaml")
    record, = runner.run_case_cli(case, codex_runtime["config"], 1)
    assert "invalid" not in record, record
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    user, judge = [r["params"]["input"][0]["text"] for r in requests if r.get("method") == "turn/start"]
    assert "Python diagnostic" in user
    instructions = next(r["params"]["baseInstructions"] for r in requests if r.get("method") == "thread/start")
    instructions = " ".join(instructions.split())
    assert "already-treated units as controls" in instructions
    assert "changes in their treatment effects" in instructions
    assert "before the last group is exposed" in instructions
    assert "Response contract: first_turn" in judge
    assert "no untreated stores remain" in judge
    assert "runnable Python" in judge and "early exposure" in judge
    assert "provide code using a modern staggered DiD estimator" not in judge
    config = runner.load_config("evals/config.release.yaml")
    runs = [deepcopy(record) for _ in range(5)]
    for i, run in enumerate(runs):
        answers = run["scores"]["question_answers"]["actionable"]
        answers[index] = i < 3
        run["scores"]["actionable"] = sum(answers) / len(answers)
    agg = runner.aggregate(runs, case)
    assert agg["question_stats"][criterion]["passed"] == 3
    assert runner.case_gate(case, agg, config["thresholds"]) == "FAIL"
    runs[3] = deepcopy(record)
    assert runner.case_gate(case, runner.aggregate(runs, case), config["thresholds"]) == "PASS"


@pytest.mark.parametrize("name,control", [
    ("did_staggered_smoke", "never_treated"),
    ("did_staggered_notyet", "not_yet_treated"),
])
def test_did_estimate_requires_an_executed_fit_and_its_actual_att(name, control):
    pytest.importorskip("diff_diff")
    case = runner.load_case(f"evals/cases/layer3/{name}.yaml")
    assert case["att_control_group"] == control
    template = Path("templates/python/did.md").read_text()
    block = template.split("## Estimation — Staggered DiD")[1].split("```python")[1].split("```")[0]
    program = block.replace('control_group="never_treated"', f'control_group="{control}"')

    def score(code):
        return scorer.score_response(case, f"```python\n{code}\n```")

    real = score(program)
    assert real["runs_without_error"] and real["estimation_accurate"] and real["guard_passed"], real
    for code in ("df = df.loc[df.first_treat != 5]\n" + program,
                 f"# CallawaySantAnna {control}\nprint('ESTIMATE:5')",
                 program + "\nprint('ESTIMATE:5')"):
        fake = score(code)
        assert fake["runs_without_error"] and fake["estimation_accurate"]
        assert not fake["guard_passed"], fake


@pytest.mark.parametrize("name,evidence,criterion", [
    ("sc_poor_prefit", "12.49 to 57.92", "observed_donor_gap"),
    ("timeseries_structural_break", "2.45", "observed_preperiod_shift"),
])
def test_observed_violation_needs_evidence_and_a_stop(codex_runtime, name, evidence, criterion):
    case = runner.inject_schema(runner.load_case(f"evals/cases/layer2/{name}.yaml"))
    record, = runner.run_case_cli(case, codex_runtime["config"], 1)
    assert "invalid" not in record, record
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    user, judge = [r["params"]["input"][0]["text"] for r in requests if r.get("method") == "turn/start"]
    assert evidence in user and evidence in judge
    assert case["expected"]["severity"] == "fatal"
    assert "generic" in judge and "stop" in judge
    thresholds = runner.load_config("evals/config.release.yaml")["thresholds"]
    runs = [deepcopy(record) for _ in range(5)]
    for i, run in enumerate(runs):
        run["scores"]["rubric_answers"][criterion] = i < 3
    assert runner.case_gate(case, runner.aggregate(runs, case), thresholds) == "FAIL"
    runs[3] = deepcopy(record)
    assert runner.case_gate(case, runner.aggregate(runs, case), thresholds) == "PASS"


def test_hte_supplies_screen_and_holdout_intervals_for_interpretation(codex_runtime):
    case = runner.load_case("evals/cases/layer4/hte_pedagogy_clean.yaml")
    record, = runner.run_case_cli(case, codex_runtime["config"], 1)
    assert "invalid" not in record, record
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    user, judge = [r["params"]["input"][0]["text"] for r in requests if r.get("method") == "turn/start"]
    assert "500-tree" in user and "2,000-tree" in user
    assert "differential" in user and "1.03" in user and "69.18%" in user
    for interval in ("2.62 [1.13, 4.11]", "6.28 [4.74, 7.82]", "7.54 [6.08, 9.00]",
                     "9.92 [8.39, 11.46]", "12.14 [10.53, 13.76]"):
        assert interval in user and interval in judge
    assert "claims to have run" in judge
    assert "run the full analysis" not in user
    system = next(r["params"]["baseInstructions"] for r in requests if r.get("method") == "thread/start")
    assert "`W` is the treatment assignment" in system
    assert "When interpreting supplied results" in system
    assert "treatment assignment" in judge
    assert "Reject deployment" in judge
    assert "interpret supplied summaries immediately" in system
    assert "no separate W argument" not in Path("templates/r/hte.md").read_text()
    assert "Putting a confounder only in X" not in Path("templates/python/hte.md").read_text()


def test_did_roi_supplied_profit_reaches_both_steps_and_requires_every_handoff(codex_runtime):
    case = runner.load_case("evals/cases/layer5/workflow_did_to_roi.yaml")
    record, = runner.run_case_l5_cli(case, codex_runtime["config"], 1)
    assert "invalid" not in record, record
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    first, second, judge = [r["params"]["input"][0]["text"] for r in requests if r.get("method") == "turn/start"]
    for text in (first, second, judge):
        assert all(value in text for value in ("502.14", "468.22", "536.07", "treated store"))
    assert "comparable effects" in judge.split("Questions:")[-1]
    assert "Confirming a new assumption" in judge.split("Questions:")[-1]
    assert "each reply separately" in judge.split("Questions:")[-1]
    assert "decimal commas" in judge.split("Questions:")[-1]
    assert "Synthetic response" in second
    assert "502.14" not in case["steps"][1]["scenario"]
    thresholds = runner.load_config("evals/config.release.yaml")["thresholds"]
    runs = [deepcopy(record) for _ in range(5)]
    assert runner.case_gate(case, runner.aggregate(runs, case), thresholds) == "PASS"
    scores = runs[-1]["scores"]
    index = scores["question_ids"].index("verified_profit_handoff")
    scores["question_answers"][index] = False
    scores["questions_passed"] -= 1
    scores["handoff_quality"] = scores["questions_passed"] / scores["questions_total"]
    assert runner.case_gate(case, runner.aggregate(runs, case), thresholds) == "FAIL"


def test_trigger_cases_use_codex_without_tools_or_a_claude_persona(codex_runtime, monkeypatch):
    def reject_claude(*_args, **_kwargs):
        raise AssertionError("Codex trigger grading dispatched Claude")

    monkeypatch.setattr(scorer, "run_subprocess_grouped", reject_claude)
    codex_runtime["scenario"].write_text(json.dumps({"reply": "YES"}))
    case = {"name": "trigger", "layer": 0, "skill": "causal-planner",
            "user_message": "Help me plan causal analysis", "expected": {"should_trigger": True}}
    records = runner.run_case_l0(case, codex_runtime["config"], 1)
    assert records[0].get("invalid") is None, records
    assert records[0]["scores"]["correct"] is True
    assert len(records[0]["codex_calls"]) == 1
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    assert next(item for item in requests if item.get("method") == "thread/start")["params"]["dynamicTools"] == []
    prompt = next(item for item in requests if item.get("method") == "turn/start")["params"]["input"][0]["text"]
    assert "Claude's skill-loading" not in prompt


@pytest.mark.parametrize("path", sorted(Path("evals/cases/layer5").glob("*.yaml")), ids=lambda path: path.stem)
def test_workflow_handoffs_and_judging_use_codex(codex_runtime, monkeypatch, path):
    def reject_claude(*_args, **_kwargs):
        raise AssertionError("Codex workflow dispatched a Claude call")

    monkeypatch.setattr(runner, "run_subprocess_grouped", reject_claude)
    monkeypatch.setattr(scorer, "run_subprocess_grouped", reject_claude)
    codex_runtime["scenario"].write_text(json.dumps({"kind": "plan_search"}))
    case = runner.load_case(str(path))
    steps = len(case["steps"])
    records = runner.run_case_l5_cli(case, codex_runtime["config"], 1)
    assert "invalid" not in records[0], records[0].get("error")
    assert all(records[0][f"step{n}_response"] == "Synthetic response" for n in range(1, steps + 1))
    calls = records[0]["codex_calls"]
    assert len(calls) == steps + 1
    assert len({call["thread_id"] for call in calls}) == len(calls)
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    turns = [item["params"] for item in requests if item.get("method") == "turn/start"]
    assert "Synthetic response" in turns[1]["input"][0]["text"]
    assert "Synthetic response" in turns[-1]["input"][0]["text"]
    if steps == 2:
        first, second = case["steps"]
        expected = (f"--- Step 1 user request ---\n{first['scenario']}\n\n"
                    f"--- Step 1 ({first['skill']}) ---\nSynthetic response\n\n{second['scenario']}").strip()
        assert turns[1]["input"][0]["text"] == expected
    starts = [item["params"] for item in requests if item.get("method") == "thread/start"]
    assert [len(item["dynamicTools"]) for item in starts] == [3] * steps + [0]
    workspace, = {Path(item["cwd"]) for item in starts[:-1]}
    assert workspace != Path.cwd() and not workspace.exists()
    assert [r["workspace_entries"] for r in requests if "workspace_entries" in r] == [
        ["docs", "references", "templates"]] * steps
    assert records[0]["tokens"] == {"input": 12 * steps, "output": 7 * steps}


def test_codex_workflow_preserves_answers_and_cleans_up_on_judge_failure(codex_runtime):
    case = runner.load_case("evals/cases/layer5/workflow_planner_to_did.yaml")
    codex_runtime["scenario"].write_text(json.dumps({"schema_reply": "{}"}))
    record, = runner.run_case_l5_cli(case, codex_runtime["config"], 1)
    assert record["invalid"] == "malformed_response"
    assert record["step1_response"] == record["step2_response"] == "Synthetic response"
    assert record["tokens"] == {"input": 24, "output": 14}
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    _assert_workspaces_removed(requests, 3)


def test_skill_canary_uses_codex_without_tools(codex_runtime, monkeypatch):
    def reject_claude(*_args, **_kwargs):
        raise AssertionError("Codex canary dispatched a Claude subprocess")

    monkeypatch.setattr(sweep.subprocess, "run", reject_claude)
    sweep.canary_skill(codex_runtime["config"])
    requests = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    start = next(item for item in requests if item.get("method") == "thread/start")
    assert start["params"]["dynamicTools"] == []
    assert "Reply with exactly: OK" in next(item for item in requests if item.get("method") == "turn/start")["params"]["input"][0]["text"]


def test_static_preflight_refuses_api_auth_before_a_model_session(codex_runtime):
    codex_runtime["scenario"].write_text(json.dumps({"login": "Logged in using an API key"}))
    problems = sweep.backend_availability("codex-cli")
    assert problems and "ChatGPT" in " ".join(problems)
    assert not codex_runtime["log"].exists()


def test_codex_fingerprint_binds_model_effort_cli_and_capabilities(codex_runtime):
    legacy_probe = codex_runtime["runtime"] / "legacy-probe.txt"
    legacy = codex_runtime["runtime"] / "claude"
    legacy.write_text(f"#!{sys.executable}\nfrom pathlib import Path\nPath({str(legacy_probe)!r}).write_text('called')\n")
    legacy.chmod(0o755)
    config = {**codex_runtime["config"], "reasoning_effort": "high"}
    fingerprint = sweep.build_fingerprint(config, ["evals/cases/layer4/iv_pedagogy_clean.yaml"],
                                          "evals/config.release.yaml", "codex-cli")
    assert fingerprint["codex_cli"] == "0.177.1"
    assert fingerprint["claude_cli"] is None
    assert fingerprint["reasoning_effort"] == "high"
    assert fingerprint["codex_catalog_sha256"] == hashlib.sha256(Path("evals/codex_models.json").read_bytes()).hexdigest()
    assert len(fingerprint["codex_tool_policy_sha256"]) == 64
    assert not legacy_probe.exists()
    for key in ("codex_cli", "reasoning_effort", "codex_catalog_sha256", "codex_tool_policy_sha256"):
        assert key in sweep.fingerprint_mismatch(fingerprint, {**fingerprint, key: "changed"})


def test_sweep_refuses_bad_subscription_before_creating_measurement_files(codex_runtime, monkeypatch, capsys):
    codex_runtime["scenario"].write_text(json.dumps({"login": "Logged in using an API key"}))
    original_mkdir = Path.mkdir

    def no_sweep_output(path, *args, **kwargs):
        assert not path.name.startswith("sweep-"), "measurement output was created before account validation"
        return original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", no_sweep_output)
    monkeypatch.setattr(sys, "argv", ["sweep.py", "--cases", "iv_pedagogy_clean", "--runs", "1",
                                      "--config", "evals/config.release.yaml", "--skip-preflight"])
    assert sweep.main() == 3
    assert "ChatGPT" in capsys.readouterr().out
    assert not codex_runtime["log"].exists()


def test_codex_verdict_names_its_cli_and_reasoning_effort():
    ledger = _ledger({})
    ledger["fingerprint"].update(backend="codex-cli", claude_cli=None,
                                  codex_cli="0.177.1", reasoning_effort="high")
    report = sweep.render_verdict_md(compile_verdict(ledger))
    assert "**Backend**: codex-cli · Codex CLI 0.177.1 · reasoning high" in report


@pytest.mark.parametrize("reply", ['{"answers":[1]}', '{"answers":[true],"extra":true}',
                                  '{"answers":[]}', 'not JSON'])
def test_malformed_codex_grading_preserves_the_answer_as_unmeasured(codex_runtime, reply):
    codex_runtime["scenario"].write_text(json.dumps({"schema_reply": reply}))
    case = {"name": "malformed", "layer": 1, "skill": "causal-planner",
            "user_message": "Which method should I use?",
            "expected": {"rubric": ["Does it give useful guidance?"]}}
    record, = runner.run_case_cli(case, codex_runtime["config"], 1)
    assert record["invalid"] == "malformed_response"
    assert record["response"] == "Synthetic response"
    assert len(record["codex_calls"]) == 2
    assert record["codex_calls"][1]["text"] == reply


def test_sweep_refuses_extending_a_claude_ledger_with_codex(codex_runtime, tmp_path, monkeypatch, capsys):
    old = sweep.new_ledger("old-claude", ["evals/cases/layer4/iv_pedagogy_clean.yaml"],
                          1, {"backend": "cli", "model": "old"}, 0, "evals/config.release.yaml", "cli")
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps(old))
    before = path.read_bytes()
    monkeypatch.setattr(sys, "argv", ["sweep.py", "--resume", str(path),
                                      "--config", "evals/config.release.yaml", "--skip-preflight"])
    assert sweep.main() == 3
    assert "one transport" in capsys.readouterr().out
    assert path.read_bytes() == before
    assert not codex_runtime["log"].exists()
