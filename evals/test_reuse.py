"""Offline decisions through the same fake transport used by the release tests."""
import hashlib
import subprocess
from copy import deepcopy
from pathlib import Path

import pytest
import reuse
import runner
import sweep
from test_codex_transport import codex_runtime as codex_runtime  # noqa: PLC0414 - pytest fixture re-export


def pin(path, ledger):
    sweep.save_ledger(ledger, path)
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def sample(codex_runtime, monkeypatch):
    monkeypatch.setattr(sweep, "_declared_dependency_versions", lambda: {"python": {"pandas": "1"}})
    monkeypatch.setattr(sweep, "_executor_versions", lambda: {"eval_python": "3.12"})
    config = runner.load_config(sweep.RELEASE_CONFIG)

    def measure(name="no_trigger_correlation"):
        path, = runner.collect_cases(case_name=name)
        ledger = sweep.new_ledger("before", [path], 5, config, 2, sweep.RELEASE_CONFIG, "codex-cli")
        # Simulate a committed baseline even while testing new orchestration in a dirty checkout.
        fp = ledger["fingerprint"]
        fp["dirty_paths"] = []
        files = subprocess.check_output(["git", "ls-tree", "--name-only", "HEAD:evals"], text=True).splitlines()
        harness = (*sweep._HARNESS_FILES, "codex_backend.py", "codex_files.py", "codex_models.json")
        fp["harness_sha256"] = hashlib.sha256(b"".join(
            subprocess.check_output(["git", "show", f"HEAD:evals/{f}"]) for f in harness if f in files
        )).hexdigest()
        candidate = deepcopy(ledger)
        case = runner.load_case(path)
        if case["layer"] == 0:
            codex_runtime["scenario"].write_text('{"reply":"NO"}')
        run = {0: runner.run_case_l0, 5: runner.run_case_l5_cli}.get(case["layer"], runner.run_case_cli)
        records = run(runner.inject_schema(case), deepcopy(config), 5)
        for result in records:
            assert not result.get("invalid"), result.get("error")
            for call in result["codex_calls"]:
                for event in call["events"]:
                    if event.get("method") == "turn/completed":
                        event["params"]["turn"]["durationMs"] = 2500
        ledger["cases"][name].update(
            slots=[{"status": "done", "result": r} for r in records],
            runs_valid=5, runs_total=5, status="done", aggregate=runner.aggregate(records, case),
            verdict="PASS", attempts=1)
        return candidate, config, ledger
    return measure


def test_verified_runs_are_compact_with_the_original_pin(sample, codex_runtime, tmp_path):
    candidate, config, saved = sample()
    source = pin(tmp_path / "before.json", saved)
    before = codex_runtime["log"].read_bytes()
    decision = reuse.plan(candidate, config, [source])["no_trigger_correlation"]
    assert decision["entry"]["verdict"] == "PASS"
    assert "slots" not in decision["entry"]
    assert decision["source"] == {"sweep_id": "before", "commit": saved["fingerprint"]["commit"],
                                   "sha256": source[1]}
    assert decision["seconds"] == 2.5
    assert codex_runtime["log"].read_bytes() == before
    assert candidate["cases"]["no_trigger_correlation"]["status"] == "pending"


def test_incomplete_invalid_or_duplicated_slots_never_borrow_a_pass(sample, tmp_path):
    candidate, config, saved = sample()
    name = "no_trigger_correlation"
    for damage in ("missing", "duplicate", "invalid", "pending", "score", "call"):
        broken = deepcopy(saved)
        slots = broken["cases"][name]["slots"]
        if damage == "missing":
            slots.pop()
        if damage == "duplicate":
            slots[1] = slots[0]
        if damage == "invalid":
            slots[0]["result"]["invalid"] = "timeout"
        if damage == "pending":
            slots[0]["status"] = "pending"
        if damage == "score":
            slots[0]["result"]["scores"] = {}
        if damage == "call":
            del slots[0]["result"]["codex_calls"]
        decision = reuse.plan(candidate, config, [pin(tmp_path / damage, broken)])[name]
        assert "entry" not in decision, damage


def test_workflow_checks_all_steps_shared_references_and_judgment(sample, tmp_path, monkeypatch):
    name = "workflow_dag_to_matching"
    candidate, config, saved = sample(name)
    source = pin(tmp_path / "workflow", saved)
    load_skill, load_refs = runner.load_skill, runner.load_references
    for changed in ("causal-iv", "causal-dag", "causal-matching", "references/lessons.md"):
        with monkeypatch.context() as edits:
            edits.setattr(runner, "load_skill", lambda skill, changed=changed: load_skill(skill) + ("edit" if changed == skill else ""))
            edits.setattr(runner, "load_references", lambda refs, changed=changed: load_refs(refs) + ("edit" if changed in refs else ""))
            decision = reuse.plan(candidate, config, [source])[name]
            assert ("entry" in decision) == (changed == "causal-iv"), (changed, decision["reason"])
            assert decision["seconds"] == 7.5
    judge = saved["cases"][name]["slots"][0]["result"]["codex_calls"][-1]
    judge["requests"][3]["params"]["input"][0]["text"] = "obsolete rubric"
    assert "entry" not in reuse.plan(candidate, config, [pin(tmp_path / "judge", saved)])[name]


def test_workflow_file_results_must_match_the_staged_checkout(sample, codex_runtime, tmp_path):
    codex_runtime["scenario"].write_text('{"kind":"plan_search"}')
    name = "workflow_planner_to_did"
    candidate, config, saved = sample(name)
    assert "entry" in reuse.plan(candidate, config, [pin(tmp_path / "good", saved)])[name]
    call = saved["cases"][name]["slots"][1]["result"]["codex_calls"][1]
    call["requests"][-1]["result"]["contentItems"][0]["text"] = "docs/causal-plans/missing/plan.md"
    decision = reuse.plan(candidate, config, [pin(tmp_path / "changed", saved)])[name]
    assert "entry" not in decision and "Glob" in decision["reason"]


def test_stale_runtime_model_grading_or_source_is_not_eligible(sample, tmp_path):
    candidate, config, saved = sample()
    name = "no_trigger_correlation"
    for field in ("judge_model", "reasoning_effort", "interpreters", "dependencies", "codex_cli",
                  "cases_sha256", "gate_sha256", "harness_sha256", "commit", "config_path",
                  "content_sha256", "dirty_paths"):
        changed = deepcopy(saved)
        changed["fingerprint"][field] = "changed"
        result = reuse.plan(candidate, config, [pin(tmp_path / field, changed)])[name]
        assert "entry" not in result, field
        assert result["seconds"] == 2.5
    candidate["fingerprint"]["dirty_paths"] = ["skills/causal-iv/SKILL.md"]
    assert "entry" in reuse.plan(candidate, config, [pin(tmp_path / "dirty-preview", saved)])[name]


def test_last_measurement_wins_including_failures_and_incomplete_followups(sample, tmp_path):
    candidate, config, saved = sample()
    name = "no_trigger_correlation"
    old = pin(tmp_path / "old", saved)
    saved.update(started="2099-01-01T00:00:00", sweep_id="later")
    entry = saved["cases"][name]
    record = entry["slots"][0]["result"]
    record["scores"].update(triggered=True, correct=False)
    judge, = record["codex_calls"]
    judge["text"] = "YES"
    for event in judge["events"]:
        params = event.get("params", {})
        if params.get("item", {}).get("phase") == "final_answer":
            params["item"]["text"] = "YES"
        if event.get("method") == "turn/completed":
            params["turn"]["items"][-1]["text"] = "YES"
    later = pin(tmp_path / "later", saved)
    decision = reuse.plan(candidate, config, [old, later])[name]
    assert decision["entry"]["verdict"] == "FAIL"
    assert decision["entry"]["aggregate"]["trigger_correct"] == 4
    with pytest.raises(ValueError, match="order"):
        reuse.plan(candidate, config, [later, old])
    entry["slots"].pop()
    incomplete = pin(tmp_path / "incomplete", saved)
    assert "entry" not in reuse.plan(candidate, config, [old, incomplete])[name]
    later[0].write_text("{}")
    with pytest.raises(ValueError, match="digest"):
        reuse.plan(candidate, config, [old, later])


def test_compact_pointer_requires_the_pinned_original_and_same_summary(sample, tmp_path):
    candidate, config, saved = sample()
    name = "no_trigger_correlation"
    raw = pin(tmp_path / "raw", saved)
    original = reuse.plan(candidate, config, [raw])[name]
    saved.update(started="2099-01-01T00:00:00", sweep_id="next")
    saved["cases"][name] = {**original["entry"], "source": original["source"]}
    mixed = pin(tmp_path / "mixed", saved)
    assert reuse.plan(candidate, config, [raw, mixed])[name] == original
    assert "entry" not in reuse.plan(candidate, config, [mixed])[name]
    saved["cases"][name]["verdict"] = "FAIL"
    changed = pin(tmp_path / "changed", saved)
    assert "entry" not in reuse.plan(candidate, config, [raw, changed])[name]


@pytest.mark.parametrize("name,asset", [
    ("iv_pedagogy_clean", "evals/data/iv_strong.csv"),
    ("report_full_artifacts", "evals/fixtures/causal-plans/loyalty-program/analysis.py"),
])
def test_changed_data_outside_preview_and_unread_fixture_require_fresh_measurement(
        sample, tmp_path, monkeypatch, name, asset):
    candidate, config, saved = sample(name)
    source = pin(tmp_path / "history", saved)
    assert "entry" in reuse.plan(candidate, config, [source])[name]
    get_bytes = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda p: get_bytes(p) + (b"\n" if p == Path(asset) else b""))
    decision = reuse.plan(candidate, config, [source])[name]
    assert "entry" not in decision and asset in decision["reason"]


def test_missing_turn_or_changed_per_call_identity_blocks_reuse(sample, tmp_path):
    candidate, config, saved = sample()
    name = "no_trigger_correlation"
    for field in ("events", "catalog_sha256", "tool_policy_sha256", "codex_cli_version", "thread_id"):
        copy = deepcopy(saved)
        call, = copy["cases"][name]["slots"][0]["result"]["codex_calls"]
        call[field] = [] if field == "events" else "unknown"
        assert "entry" not in reuse.plan(candidate, config, [pin(tmp_path / field, copy)])[name], field


def test_execution_scores_are_required_and_saved_code_is_never_run(sample, tmp_path, monkeypatch):
    name = "rdd_sharp"
    candidate, config, saved = sample(name)

    def reject(*args, **kwargs):
        pytest.fail("offline planning attempted to execute or rescore generated code")

    monkeypatch.setattr(runner, "score_response", reject)
    result = reuse.plan(candidate, config, [pin(tmp_path / "failed", saved)])[name]
    assert result["entry"]["verdict"] == "FAIL"
    del saved["cases"][name]["slots"][0]["result"]["scores"]["estimation_accurate"]
    assert "entry" not in reuse.plan(candidate, config, [pin(tmp_path / "missing", saved)])[name]


def test_forecast_requires_five_valid_samples_and_every_call_duration(sample, tmp_path):
    name = "workflow_dag_to_matching"
    candidate, config, saved = sample(name)
    for damage in ("incomplete", "invalid", "completion", "duration", "duplicate"):
        broken = deepcopy(saved)
        slots = broken["cases"][name]["slots"]
        events = slots[0]["result"]["codex_calls"][0]["events"]
        final, = [e for e in events if e.get("method") == "turn/completed"]
        if damage == "incomplete":
            slots.pop()
        if damage == "invalid":
            slots[1]["result"]["invalid"] = "timeout"
        if damage == "completion":
            events.remove(final)
        if damage == "duration":
            del final["params"]["turn"]["durationMs"]
        if damage == "duplicate":
            slots[1] = slots[0]
        decision = reuse.plan(candidate, config, [pin(tmp_path / damage, broken)])[name]
        assert decision["seconds"] is None, damage


def test_five_turns_need_independent_ephemeral_threads_and_completed_evidence(sample, tmp_path):
    candidate, config, saved = sample()
    name = "no_trigger_correlation"
    for damage in ("shared", "persistent", "thread/tokenUsage/updated", "item/completed", "usage"):
        broken = deepcopy(saved)
        slots = broken["cases"][name]["slots"]
        call, = slots[0]["result"]["codex_calls"]
        if damage == "shared":
            call["thread_id"] = slots[1]["result"]["codex_calls"][0]["thread_id"]
            call["requests"][3]["params"]["threadId"] = call["thread_id"]
            for event in call["events"]:
                params = event.get("params", {})
                if "threadId" in params:
                    params["threadId"] = call["thread_id"]
        elif damage == "persistent":
            call["requests"][2]["params"]["ephemeral"] = False
        elif damage == "usage":
            del call["usage"]
        else:
            call["events"] = [e for e in call["events"] if e.get("method") != damage]
        decision = reuse.plan(candidate, config, [pin(tmp_path / "history", broken)])[name]
        assert "entry" not in decision and decision["seconds"] is None, damage


def test_two_failed_runtime_probes_are_not_a_match(sample, tmp_path):
    candidate, config, saved = sample()
    baseline = candidate, saved
    for key, failure in (("interpreters", {"eval_python": "unknown"}),
                         ("dependencies", {"python": {"error": "unavailable: TimeoutExpired"}}),
                         ("dependencies", {"r": {"error": "unavailable"}})):
        candidate, saved = deepcopy(baseline)
        for ledger in (candidate, saved):
            ledger["fingerprint"][key] = failure
        decision = reuse.plan(candidate, config, [pin(tmp_path / key, saved)])["no_trigger_correlation"]
        assert "entry" not in decision, failure


def test_unmeasured_followup_cannot_clear_a_verified_failure(sample, tmp_path):
    name = "trigger_sc_explicit_1"
    candidate, config, saved = sample(name)
    raw = pin(tmp_path / "raw", saved)
    candidate.update(started="2099-01-01T00:00:00", sweep_id="pending")
    later = pin(tmp_path / "later", candidate)
    decision = reuse.plan(candidate, config, [raw, later])[name]
    assert decision["entry"]["verdict"] == "FAIL"
    assert decision["source"]["sha256"] == raw[1]


def test_execution_success_requires_a_program_matching_the_guards(sample, tmp_path):
    name = "dag_dagitty_r"
    candidate, config, saved = sample(name)
    scores = saved["cases"][name]["slots"][0]["result"]["scores"]
    assert not scores["has_code"]
    scores.update(runs_without_error=True, execution_error=None, guard_passed=True)
    assert "entry" not in reuse.plan(candidate, config, [pin(tmp_path / "false-success", saved)])[name]
