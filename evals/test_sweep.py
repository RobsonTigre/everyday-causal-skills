"""Unit tests for the sweep orchestrator's pure logic (ledger, verdict, resume).
Run: python3 evals/test_sweep.py   (from repo root)

The subprocess and canary layers are deliberately not exercised here — they need
a live `claude` CLI. Everything that decides a verdict is tested offline.
"""
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner  # noqa: E402
import scorer  # noqa: E402
import sweep  # noqa: E402
from sweep import (  # noqa: E402
    fingerprint_mismatch,
    load_ledger,
    render_verdict_md,
    save_ledger,
)


def _entry(layer, status="done", verdict_agg=None, attempts=1, valid=5, total=5,
           case_fields=None):
    return {
        "path": f"evals/cases/layer{layer}/x.yaml", "layer": layer, "status": status,
        "attempts": attempts, "runs_valid": valid, "runs_total": total,
        "runner_exit": 0, "aggregate": verdict_agg, "verdict": None,
        "invalid_reasons": [], "updated": "2026-07-18T09:00:00",
        # Extra case-file content (e.g. an L2 rubric) for the materialised case.
        "case_fields": case_fields or {},
    }


@contextmanager
def _materialised_cases(ledger):
    """Give a synthetic ledger real case files to point at.

    Package F: compile_verdict loads each entry's case, because the L2 contract
    (which criteria are required) lives in the case and not in the stored
    aggregate. A ledger whose paths point nowhere is no longer gradeable — which
    is the intended behaviour, so the tests supply real files rather than the
    production code learning to shrug at missing ones.
    """
    root = Path(tempfile.mkdtemp())
    real_root = sweep.REPO_ROOT
    try:
        for name, entry in ledger["cases"].items():
            layer = entry["layer"]
            d = root / "evals" / "cases" / f"layer{layer}"
            d.mkdir(parents=True, exist_ok=True)
            body = {"name": name, "layer": layer, "description": "synthetic",
                    **(entry.get("case_fields") or {})}
            (d / f"{name}.yaml").write_text(yaml.safe_dump(body))
            entry["path"] = f"evals/cases/layer{layer}/{name}.yaml"
        sweep.REPO_ROOT = root
        yield root
    finally:
        sweep.REPO_ROOT = real_root
        shutil.rmtree(root, ignore_errors=True)


def compile_verdict(ledger):
    """Test-side wrapper: materialise the ledger's cases, then run the real thing."""
    with _materialised_cases(ledger):
        return sweep.compile_verdict(ledger)


def _ledger(cases):
    return {
        "sweep_id": "sweep-test", "started": "2026-07-18T08:00:00", "runs_per_case": 5,
        "max_requeues": 2, "thresholds": None,
        "fingerprint": {"commit": "abc123", "branch": "main", "dirty_paths": [],
                        "cases_sha256": "deadbeef", "harness_sha256": "cafe",
                        "case_count": len(cases),
                        "model": "m", "judge_model": "j", "claude_cli": "v1",
                        "python": "3.9"},
        "cases": cases,
    }


_L1_PASS = {"runs_valid": 5, "runs_total": 5, "accuracy": 0.95,
            "false_positives": 0, "rate": 0.95}
_L1_FAIL = {"runs_valid": 5, "runs_total": 5, "accuracy": 0.4,
            "false_positives": 0, "rate": 0.4}
_UNMEASURED = {"runs_valid": 0, "runs_total": 5, "rate": None}


def test_verdict_all_pass():
    v = compile_verdict(_ledger({"a": _entry(1, verdict_agg=_L1_PASS),
                                 "b": _entry(1, verdict_agg=_L1_PASS)}))
    assert v["overall"] == "PASS", v["overall"]
    assert v["totals"] == {"PASS": 2, "FAIL": 0, "UNMEASURED": 0}, v["totals"]


def test_verdict_fail_dominates_unmeasured():
    v = compile_verdict(_ledger({
        "a": _entry(1, verdict_agg=_L1_FAIL),
        "b": _entry(1, status="gave_up", verdict_agg=_UNMEASURED, valid=0),
    }))
    assert v["overall"] == "FAIL", v
    assert v["totals"]["FAIL"] == 1 and v["totals"]["UNMEASURED"] == 1, v["totals"]


def test_verdict_unmeasured_when_no_real_failures():
    v = compile_verdict(_ledger({
        "a": _entry(1, verdict_agg=_L1_PASS),
        "b": _entry(1, status="gave_up", verdict_agg=_UNMEASURED, valid=0),
    }))
    assert v["overall"] == "UNMEASURED", v


def test_gave_up_case_is_unmeasured_never_fail():
    # A case that never measured must not be reported as a skill failure.
    v = compile_verdict(_ledger({"a": _entry(4, status="gave_up",
                                             verdict_agg=None, valid=0)}))
    assert v["cases"]["a"]["verdict"] == "UNMEASURED", v["cases"]["a"]


def test_verdict_rolls_up_per_layer():
    v = compile_verdict(_ledger({
        "a": _entry(0, verdict_agg={"runs_valid": 5, "runs_total": 5,
                                    "trigger_correct": 5, "rate": 1.0}),
        "b": _entry(1, verdict_agg=_L1_FAIL),
        "c": _entry(1, verdict_agg=_L1_PASS),
    }))
    assert v["layers"]["0"] == {"PASS": 1, "FAIL": 0, "UNMEASURED": 0}, v["layers"]
    assert v["layers"]["1"] == {"PASS": 1, "FAIL": 1, "UNMEASURED": 0}, v["layers"]


def test_verdict_markdown_names_failing_cases():
    v = compile_verdict(_ledger({"good": _entry(1, verdict_agg=_L1_PASS),
                                 "bad": _entry(1, verdict_agg=_L1_FAIL)}))
    md = render_verdict_md(v)
    assert "Cases not passing" in md
    assert "| bad |" in md
    assert "FAIL" in md


def test_verdict_markdown_flags_dirty_tree():
    ledger = _ledger({"a": _entry(1, verdict_agg=_L1_PASS)})
    ledger["fingerprint"]["dirty_paths"] = ["evals/scorer.py"]
    md = render_verdict_md(compile_verdict(ledger))
    assert "dirty" in md.lower(), md


def test_verdict_markdown_omits_deferred_section_when_none_present():
    # 0 of 180 real cases set deferred_rubric today — the section must not
    # appear at all, not appear empty, so today's verdicts render unchanged.
    v = compile_verdict(_ledger({"a": _entry(1, verdict_agg=_L1_PASS)}))
    md = render_verdict_md(v)
    assert "Deferred criteria" not in md, md


def test_verdict_markdown_lists_deferred_criteria_per_case():
    agg = {**_L1_PASS, "deferred_rubric": ["Was the adjustment set justified?"]}
    v = compile_verdict(_ledger({"a": _entry(1, verdict_agg=agg)}))
    md = render_verdict_md(v)
    assert "Deferred criteria" in md, md
    assert "Was the adjustment set justified?" in md, md
    assert "**a**" in md, md


def test_l2_grading_contract_flows_end_to_end_through_verdict_rendering():
    # 1f-b acceptance test: response_contract / deferred_rubric must survive
    # the FULL L2 path — score_response's L2 dispatch (which only had access
    # to `expected` + a bare `rubric` list, not the full case, so the fields
    # were silently dropped before this fix) -> aggregate()'s L2 branch ->
    # compile_verdict -> render_verdict_md. Proving each layer in isolation
    # was not enough; this is what D2 actually needs for report_no_artifacts.
    case = {
        "name": "l2_probe", "layer": 2, "skill": "causal-dag", "user_message": "hi",
        "expected": {"must_flag": []},
        "response_contract": "first_turn",
        "deferred_rubric": ["Was the adjustment set justified?"],
    }

    real_judge = scorer._call_judge
    scorer._call_judge = lambda prompt, n, config=None, debug=False, label="": [False] * n
    try:
        scores = scorer.score_response(case, "some response", {})
    finally:
        scorer._call_judge = real_judge

    assert scores["response_contract"] == "first_turn", scores
    assert scores["deferred_rubric"] == ["Was the adjustment set justified?"], scores

    runs = [{"run": i + 1, "scores": scores, "tokens": {"input": 0, "output": 0}}
            for i in range(5)]
    agg = runner.aggregate(runs, case)
    assert agg["response_contract"] == "first_turn", agg
    assert agg["deferred_rubric"] == ["Was the adjustment set justified?"], agg

    verdict = compile_verdict(_ledger({"l2_probe": _entry(2, verdict_agg=agg)}))
    assert verdict["cases"]["l2_probe"]["aggregate"]["deferred_rubric"] == \
        ["Was the adjustment set justified?"], verdict

    md = render_verdict_md(verdict)
    assert "Deferred criteria" in md, md
    assert "Was the adjustment set justified?" in md, md
    assert "**l2_probe**" in md, md


def test_l2_grading_contract_absent_flows_end_to_end_safely():
    # The mirror case: 0 of 180 real L2 cases set either field today, so this
    # is the path every one of them takes through the same full pipeline.
    case = {
        "name": "l2_probe_absent", "layer": 2, "skill": "causal-dag",
        "user_message": "hi", "expected": {"must_flag": []},
    }
    real_judge = scorer._call_judge
    scorer._call_judge = lambda prompt, n, config=None, debug=False, label="": [False] * n
    try:
        scores = scorer.score_response(case, "some response", {})
    finally:
        scorer._call_judge = real_judge

    runs = [{"run": i + 1, "scores": scores, "tokens": {"input": 0, "output": 0}}
            for i in range(5)]
    agg = runner.aggregate(runs, case)
    assert agg["response_contract"] is None, agg
    assert agg["deferred_rubric"] == [], agg

    verdict = compile_verdict(_ledger({"l2_probe_absent": _entry(2, verdict_agg=agg)}))
    md = render_verdict_md(verdict)
    assert "Deferred criteria" not in md, md


# --- Ledger durability and resume safety ---

def test_verdict_reflects_corrected_gate_without_rerunning():
    # A gate fix must be applicable to measurements already collected. Same ledger,
    # different threshold -> different verdict, no models re-run.
    ledger = _ledger({"borderline": _entry(
        1, verdict_agg={"runs_valid": 5, "runs_total": 5, "accuracy": 0.75,
                        "false_positives": 0, "rate": 0.75})})
    assert compile_verdict(ledger)["overall"] == "FAIL"
    ledger["thresholds"] = {"layer1": {"accuracy": 0.7}}
    assert compile_verdict(ledger)["overall"] == "PASS"


def test_ledger_round_trip():
    ledger = _ledger({"a": _entry(1, verdict_agg=_L1_PASS)})
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "ledger.json"
        save_ledger(ledger, p)
        assert load_ledger(p) == ledger
        assert not p.with_suffix(".tmp").exists(), "temp file left behind"


def test_resume_rejects_changed_code_or_cases():
    base = _ledger({})["fingerprint"]
    assert fingerprint_mismatch(base, dict(base)) == []
    assert "commit" in fingerprint_mismatch(base, {**base, "commit": "other"})
    assert "cases_sha256" in fingerprint_mismatch(base, {**base, "cases_sha256": "x"})
    assert "judge_model" in fingerprint_mismatch(base, {**base, "judge_model": "z"})
    # Editing scorer.py mid-sweep changes what the numbers mean, even on one commit.
    assert "harness_sha256" in fingerprint_mismatch(base, {**base, "harness_sha256": "x"})


def test_resume_tolerates_dirty_path_changes():
    # Editing an unrelated file mid-sweep should not invalidate a resume.
    base = _ledger({})["fingerprint"]
    other = {**base, "dirty_paths": ["README.md"]}
    assert fingerprint_mismatch(base, other) == []


# --- Staleness reporting (T1.3) ---
#
# `fingerprint_mismatch` has always known when a stored result stopped describing the
# tree, but only resume ever asked it. Nothing told a person — or an agent — reading a
# ledger or a verdict that HEAD had moved past it. On 2026-08-04 that cost a full
# diagnosis: the 2026-08-03 L4 sweep was mined as current evidence when 24 of its 37
# case files, 7 skill files and both scorer.py and runner.py had changed underneath it.

def test_staleness_report_is_empty_for_an_identical_fingerprint():
    base = _ledger({})["fingerprint"]
    assert sweep.staleness_report(base, dict(base)) == []


def test_staleness_report_names_each_moved_measurement_key():
    base = _ledger({})["fingerprint"]
    stale = {**base, "commit": "3bf5738", "cases_sha256": "x", "harness_sha256": "y"}
    report = sweep.staleness_report(stale, base)
    joined = "\n".join(report)
    assert "commit" in joined, report
    assert "cases_sha256" in joined, report
    assert "harness_sha256" in joined, report


def test_staleness_report_explains_what_a_moved_key_means():
    """A reader must not have to know what `cases_sha256` is to act on the warning.

    The whole failure mode is a human reading a stale verdict and believing it. A bare
    key name is jargon; the line has to say the cases that did the grading changed.
    """
    base = _ledger({})["fingerprint"]
    report = sweep.staleness_report({**base, "cases_sha256": "x"}, base)
    joined = " ".join(report).lower()
    assert "case" in joined, report
    assert any(w in joined for w in ("changed", "moved", "differ")), report


def test_staleness_report_ignores_keys_that_do_not_change_the_measurement():
    """Mirrors `fingerprint_mismatch`: a dirty unrelated file, or a corrected gate,
    does not make a stored result describe a different measurement."""
    base = _ledger({})["fingerprint"]
    assert sweep.staleness_report({**base, "dirty_paths": ["README.md"]}, base) == []
    assert sweep.staleness_report({**base, "gate_sha256": "different"}, base) == []


def test_every_measurement_key_has_a_plain_language_meaning():
    """Invariant pin, not a feature test — its job is to fail for whoever adds a key.

    `staleness_report` indexes `_KEY_MEANING` directly, so a new MEASUREMENT_KEY without
    a meaning is a KeyError inside the check that is supposed to be warning you about
    drift. Verified as a real pin by removing a key and watching this fail.
    """
    missing = [k for k in sweep.MEASUREMENT_KEYS if k not in sweep._KEY_MEANING]
    assert missing == [], f"MEASUREMENT_KEYS without a plain-language meaning: {missing}"


def test_staleness_report_flags_a_ledger_with_no_fingerprint_at_all():
    """A pre-fingerprint ledger is maximally stale, not silently comparable."""
    base = _ledger({})["fingerprint"]
    report = sweep.staleness_report({}, base)
    assert report, "a fingerprint-less ledger must not read as current"


def test_verdict_markdown_warns_when_the_measured_tree_has_moved():
    """T1.3's report has to reach the artifact people actually read.

    `staleness_report` landed as a pure function that only `repo_doctor` called, so a
    stale `verdict.md` still presented itself as a current statement about the repo.
    That is precisely how the 2026-08-03 sweep was mined as evidence on 2026-08-04:
    nobody runs `repo_doctor` before reading a verdict they already have open.
    """
    ledger = _ledger({"a": _entry(1, verdict_agg=_L1_PASS)})
    v = compile_verdict(ledger)
    current = {**ledger["fingerprint"], "commit": "dda4885", "cases_sha256": "moved"}
    md = render_verdict_md(v, current)
    assert "STALE" in md.upper(), md
    assert "cases_sha256" in md, md
    assert "commit" in md, md


def test_verdict_markdown_staleness_warning_explains_each_moved_key():
    """Same reason `staleness_report` spells the keys out: a bare `cases_sha256` in a
    verdict tells a reader nothing about whether to trust the numbers above it."""
    ledger = _ledger({"a": _entry(1, verdict_agg=_L1_PASS)})
    v = compile_verdict(ledger)
    md = render_verdict_md(v, {**ledger["fingerprint"], "cases_sha256": "moved"})
    assert "the case files that did the grading" in md, md


def test_verdict_markdown_has_no_staleness_warning_when_the_tree_has_not_moved():
    """Discriminating half — a warning on every verdict is a warning on none."""
    ledger = _ledger({"a": _entry(1, verdict_agg=_L1_PASS)})
    v = compile_verdict(ledger)
    md = render_verdict_md(v, dict(ledger["fingerprint"]))
    assert "stale" not in md.lower(), md


def test_verdict_markdown_without_a_current_fingerprint_is_unchanged():
    """Pin, not a red test: this passes today and must keep passing.

    Every stored verdict and the release-verdict writer render with no tree to compare
    against. Rendering must stay byte-compatible there rather than growing a warning
    that says nothing.
    """
    v = compile_verdict(_ledger({"a": _entry(1, verdict_agg=_L1_PASS)}))
    assert "stale" not in render_verdict_md(v).lower()


# --- Requeue selection ---

def test_only_unmeasured_cases_are_pending():
    ledger = _ledger({
        "measured_pass": _entry(1, verdict_agg=_L1_PASS),
        "measured_fail": _entry(1, verdict_agg=_L1_FAIL),
        "not_measured": _entry(1, status="invalid", verdict_agg=_UNMEASURED, valid=0),
    })
    pending = [n for n, c in ledger["cases"].items() if c["status"] != "done"]
    # A real miss is a result; only the unmeasured case is worth re-running.
    assert pending == ["not_measured"], pending


def test_run_case_slots_preserves_accepted_slots_and_requeues_only_the_rest():
    # The core slot-checkpointing guarantee: 4 already-accepted runs must
    # survive untouched, and only the still-missing slot is re-attempted —
    # the old whole-case design discarded all 5 when even one failed.
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        accepted = [{"run": i + 1, "scores": {"correct_method": True},
                     "tokens": {"input": 0, "output": 0}} for i in range(4)]
        case_entry = {
            "layer": 1,
            "slots": [{"status": "done", "result": r} for r in accepted]
                     + [{"status": "pending", "result": None}],
        }

        calls = {"n": 0}

        def fake(*a, **k):
            calls["n"] += 1
            class _Proc:
                returncode, stderr, stdout = 1, "boom", ""
            return _Proc()

        real = scorer.run_subprocess_grouped
        scorer.run_subprocess_grouped = fake
        try:
            patch = sweep.run_case_slots("x", case_entry, "evals/config.yaml", sweep_dir, 5, None)
        finally:
            scorer.run_subprocess_grouped = real

        assert calls["n"] == 1, calls  # only the missing slot was attempted
        assert patch["status"] == "invalid", patch
        assert "4 of 5" in patch["error"], patch
        done_slots = [s for s in patch["slots"] if s["status"] == "done"]
        assert len(done_slots) == 4, patch["slots"]
        assert [s["result"] for s in done_slots] == accepted, patch["slots"]


def test_run_case_slots_all_done_computes_verdict_without_rerunning():
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        case_path = sweep_dir / "x.yaml"
        case_path.write_text(yaml.dump({"name": "x", "layer": 1}))
        results = [{"run": i + 1, "scores": {"correct_method": True},
                    "tokens": {"input": 0, "output": 0}} for i in range(5)]
        case_entry = {"layer": 1, "path": str(case_path),
                      "slots": [{"status": "done", "result": r} for r in results]}

        def fake(*a, **k):
            raise AssertionError("no slot should be re-run once all are accepted")

        real = scorer.run_subprocess_grouped
        scorer.run_subprocess_grouped = fake
        try:
            patch = sweep.run_case_slots("x", case_entry, "evals/config.yaml", sweep_dir, 5, None)
        finally:
            scorer.run_subprocess_grouped = real

        assert patch["status"] == "done", patch
        assert patch["verdict"] == "PASS", patch
        assert patch["aggregate"]["runs_valid"] == 5, patch


def test_run_one_slot_treats_exit_2_as_a_real_measurement():
    # exit 2 means runner.py measured the run and it was invalid — that is a
    # result, not a crash, and must not be discarded/retried forever.
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        out_json = sweep_dir / "case-x-slot0.json"

        class _Proc:
            returncode, stderr, stdout = 2, "", ""

        def fake(cmd, timeout=None, cwd=None):
            out_json.write_text(json.dumps({
                "cases": [{"name": "x", "layer": 1, "aggregate": {"rate": None},
                          "verdict": "UNMEASURED", "invalid_reasons": ["skill_timeout"],
                          "run_records": [{"run": 1, "scores": {}, "invalid": "skill_timeout",
                                           "error": "timed out"}]}]}))
            return _Proc()

        real = scorer.run_subprocess_grouped
        scorer.run_subprocess_grouped = fake
        try:
            result = sweep.run_one_slot("x", 0, "evals/config.yaml", sweep_dir)
        finally:
            scorer.run_subprocess_grouped = real
        assert result is not None, result
        assert result["invalid"] == "skill_timeout", result


def test_run_one_slot_reconciles_matching_orphan_without_model_call():
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        record = {"run": 1, "scores": {"accuracy": 1.0}}
        (sweep_dir / "case-x-slot0.json").write_text(json.dumps({
            "cases": [{"name": "x", "layer": 1, "run_records": [record]}]}))

        real = scorer.run_subprocess_grouped
        scorer.run_subprocess_grouped = lambda *a, **k: (
            _ for _ in ()).throw(AssertionError("orphan must be reconciled"))
        try:
            result = sweep.run_one_slot("x", 0, "evals/config.yaml", sweep_dir)
        finally:
            scorer.run_subprocess_grouped = real
        assert result == record, result


def test_reconciled_orphan_is_durable_and_skipped_after_reload():
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        case_path = sweep_dir / "x.yaml"
        case_path.write_text(yaml.dump({"name": "x", "layer": 1}))
        record = {"run": 1, "scores": {"accuracy": 1.0}}
        (sweep_dir / "case-x-slot0.json").write_text(json.dumps({
            "cases": [{"name": "x", "layer": 1, "run_records": [record]}]}))
        ledger = _ledger({"x": {
            "layer": 1,
            "path": str(case_path),
            "status": "pending",
            "slots": [{"status": "pending", "result": None}],
        }})
        ledger_path = sweep_dir / "ledger.json"
        save_ledger(ledger, ledger_path)

        reconciled = sweep.run_one_slot(
            "x", 0, "evals/config.yaml", sweep_dir)
        ledger["cases"]["x"]["slots"][0] = {
            "status": "done", "result": reconciled}
        save_ledger(ledger, ledger_path)

        resumed = load_ledger(ledger_path)
        real = sweep.run_one_slot
        sweep.run_one_slot = lambda *a, **k: (
            _ for _ in ()).throw(
                AssertionError("completed reconciled slot must skip subprocess"))
        try:
            patch = sweep.run_case_slots(
                "x", resumed["cases"]["x"], "evals/config.yaml",
                sweep_dir, 1, None)
        finally:
            sweep.run_one_slot = real
        assert patch["status"] == "done", patch
        assert patch["slots"][0]["result"] == record


def test_run_case_slots_checkpoints_each_completed_slot_immediately():
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        case_path = sweep_dir / "x.yaml"
        case_path.write_text(yaml.dump({"name": "x", "layer": 1}))
        case_entry = {
            "layer": 1, "path": str(case_path),
            "slots": [{"status": "pending", "result": None} for _ in range(2)],
        }
        calls = []
        real = sweep.run_one_slot
        sweep.run_one_slot = lambda name, i, config, out: {
            "run": 1, "scores": {"accuracy": 1.0}}
        try:
            patch = sweep.run_case_slots(
                "x", case_entry, "evals/config.yaml", sweep_dir, 2, None,
                checkpoint_slot=lambda i, slot: calls.append((i, slot)))
        finally:
            sweep.run_one_slot = real
        assert [i for i, _ in calls] == [0, 1], calls
        assert all(slot["status"] == "done" for _, slot in calls), calls
        assert patch["status"] == "done", patch


def test_run_case_slots_never_marks_an_invalid_measurement_done():
    # Confirmed bug: a slot is "done" whenever run_one_slot returns
    # non-None, but exit 2 (measured-but-invalid, e.g. a skill_timeout that
    # survived its own retry budget) also returns non-None. Reproduced: 4
    # valid + 1 exit-2-invalid slot must NOT report status: done / PASS —
    # that is a case with an incomplete measurement claiming to be trustworthy.
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        accepted = [{"run": i + 1, "scores": {"accuracy": 1.0},
                     "tokens": {"input": 0, "output": 0}} for i in range(4)]
        case_entry = {
            "layer": 1,
            "slots": [{"status": "done", "result": r} for r in accepted]
                     + [{"status": "pending", "result": None}],
        }

        class _Proc:
            returncode, stderr, stdout = 2, "", ""

        def fake(cmd, timeout=None, cwd=None):
            out_path = [a for a in cmd if str(a).endswith(".json")][0]
            Path(out_path).write_text(json.dumps({
                "cases": [{"name": "x", "layer": 1,
                          "aggregate": {"rate": None, "runs_valid": 0, "runs_total": 1},
                          "verdict": "UNMEASURED", "invalid_reasons": ["skill_timeout"],
                          "run_records": [{"run": 1, "scores": {}, "invalid": "skill_timeout",
                                           "error": "timed out"}]}]}))
            return _Proc()

        real = scorer.run_subprocess_grouped
        scorer.run_subprocess_grouped = fake
        try:
            patch = sweep.run_case_slots("x", case_entry, "evals/config.yaml", sweep_dir, 5, None)
        finally:
            scorer.run_subprocess_grouped = real

        assert patch["status"] != "done", patch
        assert patch.get("verdict") != "PASS", patch
        done_slots = [s for s in patch["slots"] if s["status"] == "done"]
        assert len(done_slots) == 4, patch["slots"]  # the 4 valid ones stay accepted
        assert "skill_timeout" in (patch.get("invalid_reasons") or []), patch


def _done_case_entry(sweep_dir, name, layer, case_body, run_scores):
    """A case_entry with every slot pre-accepted, wired to a real on-disk case
    file — the shape `run_case_slots` needs to reach its aggregation step."""
    case_path = sweep_dir / f"{name}.yaml"
    case_path.write_text(yaml.dump({"name": name, "layer": layer, **case_body}))
    results = [{"run": i + 1, "scores": dict(scores),
                "tokens": {"input": 0, "output": 0}} for i, scores in enumerate(run_scores)]
    return {"layer": layer, "path": str(case_path),
            "slots": [{"status": "done", "result": r} for r in results]}


def _run_slots_without_rerunning(name, case_entry, sweep_dir):
    def fake(*a, **k):
        raise AssertionError("no slot should be re-run once all are accepted")

    real = scorer.run_subprocess_grouped
    scorer.run_subprocess_grouped = fake
    try:
        return sweep.run_case_slots(name, case_entry, "evals/config.yaml", sweep_dir, 5, None)
    finally:
        scorer.run_subprocess_grouped = real


def test_run_case_slots_multi_flag_l2_partial_coverage_fails_through_sweep():
    # The D9-fix regression: run_case_slots() must load the real case (with its
    # declared must_flag) before aggregating, not the stripped {"layer": layer}
    # dict — otherwise a 2-flag case where every run catches only 1 of 2 flags
    # wrongly reports PASS through the sweep path.
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        case_entry = _done_case_entry(
            sweep_dir, "multi_flag_case", 2,
            {"expected": {"must_flag": ["flag_a", "flag_b"], "severity": "serious"}},
            [{"violation_detected": True, "flags_coverage": 0.5, "severity_correct": True}] * 5,
        )
        patch = _run_slots_without_rerunning("multi_flag_case", case_entry, sweep_dir)

        assert patch["status"] == "done", patch
        assert patch["aggregate"]["detected"] == 0, patch["aggregate"]
        assert patch["verdict"] == "FAIL", patch


def test_run_case_slots_single_flag_l2_case_unaffected():
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        case_entry = _done_case_entry(
            sweep_dir, "single_flag_case", 2,
            {"expected": {"must_flag": ["flag_a"], "severity": "serious"}},
            [{"violation_detected": True, "flags_coverage": 1.0, "severity_correct": True}] * 5,
        )
        patch = _run_slots_without_rerunning("single_flag_case", case_entry, sweep_dir)

        assert patch["aggregate"]["detected"] == 5, patch["aggregate"]
        assert patch["verdict"] == "PASS", patch


def test_run_case_slots_l4_legacy_runs_use_case_declared_rubric_dimensions():
    # Same root cause, same fix: aggregate()'s L4 branch falls back to the
    # case's own `rubric` dict when no run reports `dimensions_present` (old-
    # ledger runs). Through the stripped case dict this fell back further, to
    # "assume all three dimensions", forcing an undeclared `actionable` to a
    # phantom 0.0 instead of skipping it — turning a real PASS into a FAIL.
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        case_entry = _done_case_entry(
            sweep_dir, "l4_legacy_case", 4,
            {"rubric": {"pedagogy": ["q1"], "safety": ["q2"]}},
            [{"pedagogy": 1.0, "safety": 1.0}] * 5,  # no actionable, no dimensions_present
        )
        patch = _run_slots_without_rerunning("l4_legacy_case", case_entry, sweep_dir)

        assert patch["aggregate"]["actionable"] is None, patch["aggregate"]
        assert patch["aggregate"]["pedagogy"] == 1.0, patch["aggregate"]
        assert patch["verdict"] == "PASS", patch


def _l2_rubric_case_body(*specs):
    return {"expected": {"must_flag": []},
            "rubric": [{"id": cid, "question": f"{cid}?", "required": req}
                       for cid, req in specs]}


def _l2_run_scores(answers):
    return {"violation_detected": True, "flags_coverage": 1.0, "severity_correct": True,
            "rubric_answers": answers,
            "rubric_coverage": (sum(answers.values()) / len(answers)) if answers else 0.0}


def test_run_case_slots_l2_required_criterion_gates_through_the_sweep_path():
    """Package F's gate has to engage where the release sweep actually runs.

    D9 shipped a correct `aggregate()` fix that never fired, because the sweep
    handed it a stripped case dict. Unit-testing the gate alone would have missed
    that, so the required-criterion rule is checked here, through run_case_slots.
    """
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        case_entry = _done_case_entry(
            sweep_dir, "rubric_gated_case", 2,
            _l2_rubric_case_body(("must_hold", True)),
            [_l2_run_scores({"must_hold": i < 3}) for i in range(5)],   # 3/5
        )
        patch = _run_slots_without_rerunning("rubric_gated_case", case_entry, sweep_dir)

        crit = patch["aggregate"]["rubric_criteria"]["must_hold"]
        assert crit["passed"] == 3 and crit["valid"] == 5, crit
        assert patch["verdict"] == "FAIL", patch   # detection is perfect; the criterion is not


def test_run_case_slots_l2_partial_answers_are_unmeasured_through_the_sweep_path():
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        scores = [_l2_run_scores({"must_hold": True}) for _ in range(4)]
        scores.append(_l2_run_scores({}))    # accepted run, no answer for the criterion
        case_entry = _done_case_entry(
            sweep_dir, "partial_answer_case", 2,
            _l2_rubric_case_body(("must_hold", True)), scores)
        patch = _run_slots_without_rerunning("partial_answer_case", case_entry, sweep_dir)

        crit = patch["aggregate"]["rubric_criteria"]["must_hold"]
        assert crit["answered"] == 4 and crit["valid"] == 5, crit
        assert crit["rate"] is None, crit
        assert patch["verdict"] == "UNMEASURED", patch


def test_verdict_reports_a_legacy_l2_ledger_as_unmeasured_with_the_reason():
    """A pre-F ledger has no per-question answers. Recompiling against it must say
    so, rather than grading the case under the rule it was measured with."""
    legacy_agg = {"runs_valid": 5, "runs_total": 5, "detected": 5, "severity_ok": 5,
                  "rate": 1.0, "rubric_coverage": 1.0}
    v = compile_verdict(_ledger({"old_case": _entry(
        2, verdict_agg=legacy_agg,
        case_fields=_l2_rubric_case_body(("must_hold", True)))}))

    assert v["cases"]["old_case"]["verdict"] == "UNMEASURED", v["cases"]["old_case"]
    reason = v["cases"]["old_case"]["unmeasured_reason"]
    assert "predates" in reason and "rerun" in reason, reason
    assert v["overall"] == "UNMEASURED", v["overall"]


def test_verdict_markdown_reports_each_required_criterion_and_its_rate():
    agg = {"runs_valid": 5, "runs_total": 5, "detected": 5, "severity_ok": 5, "rate": 1.0,
           "rubric_criteria": {
               "must_hold": {"question": "Does it hold?", "required": True,
                             "passed": 4, "answered": 5, "valid": 5, "rate": 0.8},
               "fyi": {"question": "Nice to have?", "required": False,
                       "passed": 1, "answered": 5, "valid": 5, "rate": 0.2},
           }}
    v = compile_verdict(_ledger({"rubric_case": _entry(
        2, verdict_agg=agg, case_fields=_l2_rubric_case_body(("must_hold", True),
                                                             ("fyi", False)))}))
    md = render_verdict_md(v)

    assert "must_hold" in md and "fyi" in md, md
    assert "4/5" in md, md                      # the rate as measured, not a mean
    assert "required" in md.lower(), md
    # An informational criterion must be visibly distinguishable from a gating one.
    fyi_line = [ln for ln in md.splitlines() if "fyi" in ln][0]
    assert "informational" in fyi_line.lower(), fyi_line


def test_a_rejected_criterion_block_gets_a_reason_and_never_renders_as_a_rate():
    """The gate, the reason and the table must agree on what "complete" means.

    A forged `rate: 1.0` over 4-of-5 answers gates UNMEASURED. If the reason and the
    renderer still keyed off the stored rate, the verdict would print a confident
    `4/5` with no explanation — a case the gate refused to grade, rendered as a pass.
    """
    agg = {"runs_valid": 5, "runs_total": 5, "detected": 5, "severity_ok": 5, "rate": 1.0,
           "rubric_criteria": {
               "must_hold": {"question": "Does it hold?", "required": True,
                             "passed": 4, "answered": 4, "valid": 5, "rate": 1.0},
           }}
    v = compile_verdict(_ledger({"rubric_case": _entry(
        2, verdict_agg=agg,
        case_fields=_l2_rubric_case_body(("must_hold", True)))}))
    assert v["cases"]["rubric_case"]["verdict"] == "UNMEASURED", v["cases"]

    reason = v["cases"]["rubric_case"]["unmeasured_reason"]
    assert reason and "must_hold" in reason, reason
    assert "4" in reason and "5" in reason, reason   # says how far short it fell

    md = render_verdict_md(v)
    crit_line = [ln for ln in md.splitlines()
                 if "must_hold" in ln and ln.startswith("|")][0]
    rate_cell = crit_line.split("|")[4].strip()
    # No "N/M" anywhere in the cell: that form is the pass rate, and a gap must not
    # be mistakable for one.
    assert not re.search(r"\d+\s*/\s*\d+", rate_cell), rate_cell
    assert rate_cell.startswith("—") and "answered" in rate_cell, rate_cell
    assert reason in md, md


def test_self_contradicting_counts_are_named_as_untrustworthy_not_merely_incomplete():
    """`passed` above `answered` is not a gap in the data, it is data that cannot be
    true — the reader needs to know to rerun rather than to chase a missing answer."""
    agg = {"runs_valid": 5, "runs_total": 5, "detected": 5, "severity_ok": 5, "rate": 1.0,
           "rubric_criteria": {
               "must_hold": {"question": "Does it hold?", "required": True,
                             "passed": 99, "answered": 5, "valid": 5, "rate": 1.0},
           }}
    v = compile_verdict(_ledger({"rubric_case": _entry(
        2, verdict_agg=agg,
        case_fields=_l2_rubric_case_body(("must_hold", True)))}))
    assert v["cases"]["rubric_case"]["verdict"] == "UNMEASURED", v["cases"]
    reason = v["cases"]["rubric_case"]["unmeasured_reason"]
    assert "contradict" in reason and "must_hold" in reason, reason

    crit_line = [ln for ln in render_verdict_md(v).splitlines()
                 if "must_hold" in ln and ln.startswith("|")][0]
    assert "inconsistent" in crit_line, crit_line


def test_a_drifted_l4_ledger_says_which_rubric_moved_not_just_unmeasured():
    """UNMEASURED with no reason sends the reader back to the ledger to work out
    whether to rerun or recompile. For L4 drift the answer is always rerun, and the
    verdict should say which questions stopped matching so the reader can see the
    rubric moved rather than suspecting the judge.
    """
    agg = {"runs_valid": 5, "runs_total": 5, "pedagogy": 0.2, "safety": None,
           "actionable": None, "overall": 0.2, "rate": None,
           "question_drift": ["pedagogy[1]: graded 'Is it tailored?', "
                              "the case now asks 'Does it name a method skill?'"]}
    v = compile_verdict(_ledger({"drifted_case": _entry(
        4, verdict_agg=agg,
        case_fields={"rubric": {"pedagogy": ["Is it clear?",
                                             "Does it name a method skill?"]}})}))

    assert v["cases"]["drifted_case"]["verdict"] == "UNMEASURED", v["cases"]
    reason = v["cases"]["drifted_case"]["unmeasured_reason"]
    assert reason and "pedagogy[1]" in reason, reason
    assert "rerun" in reason, reason
    assert reason in render_verdict_md(v)


def _l4_rubric_case_body(*specs):
    return {"rubric": {"actionable": [
        {"id": qid, "question": f"{qid}?", "required": req} for qid, req in specs]}}


def test_a_recompiled_l4_ledger_says_which_questions_it_could_not_find():
    """The real shape of the 2026-08-04 baseline read through `--recompile`.

    Its stored `question_stats` are keyed positionally (`actionable[0]`) because it
    was measured before the rubric ids existed. The gate looks required questions up
    by id, finds nothing, and correctly refuses — but a silent UNMEASURED sends the
    reader hunting for a broken judge instead of an aggregate that predates the ids.
    """
    agg = {"runs_valid": 5, "runs_total": 5, "pedagogy": None, "safety": None,
           "actionable": 1.0, "overall": 1.0, "rate": 1.0,
           "question_stats": {"actionable[0]": {"question": "tailored?", "passed": 5,
                                                "answered": 5, "valid": 5, "rate": 1.0}}}
    v = compile_verdict(_ledger({"positional_case": _entry(
        4, verdict_agg=agg, case_fields=_l4_rubric_case_body(("tailored", True)))}))

    assert v["cases"]["positional_case"]["verdict"] == "UNMEASURED", v["cases"]
    reason = v["cases"]["positional_case"]["unmeasured_reason"]
    assert reason and "tailored" in reason, reason
    assert reason in render_verdict_md(v)


def test_a_partly_answered_l4_question_says_how_far_short_it_fell():
    agg = {"runs_valid": 5, "runs_total": 5, "pedagogy": None, "safety": None,
           "actionable": 1.0, "overall": 1.0, "rate": 1.0,
           "question_stats": {"tailored": {"question": "tailored?", "passed": 4,
                                           "answered": 4, "valid": 5, "rate": None}}}
    v = compile_verdict(_ledger({"partial_case": _entry(
        4, verdict_agg=agg, case_fields=_l4_rubric_case_body(("tailored", True)))}))

    reason = v["cases"]["partial_case"]["unmeasured_reason"]
    assert reason and "tailored" in reason, reason
    assert "4" in reason and "5" in reason, reason


def _l4_stats(*specs):
    """`question_stats` blocks: (id, passed, answered, required)."""
    return {qid: {"question": f"{qid}?", "required": req, "passed": p,
                  "answered": a, "valid": 5, "rate": p / 5 if a == 5 else None}
            for qid, p, a, req in specs}


def _l4_agg(stats, rate=0.7):
    return {"runs_valid": 5, "runs_total": 5, "pedagogy": None, "safety": None,
            "actionable": rate, "overall": rate, "rate": rate, "question_stats": stats}


def test_verdict_markdown_reports_each_l4_question_and_its_rate():
    """Every one of the 14 failures under the per-question floor is a per-question
    failure — not one is a dimension-mean failure. A verdict that prints only FAIL
    therefore names nothing, and the reader has to open the ledger to learn anything.
    """
    agg = _l4_agg(_l4_stats(("tailored", 5, 5, True), ("names_method", 2, 5, True),
                            ("cites_paper", 1, 5, False)))
    v = compile_verdict(_ledger({"l4_case": _entry(
        4, verdict_agg=agg, case_fields=_l4_rubric_case_body(
            ("tailored", True), ("names_method", True), ("cites_paper", False)))}))
    assert v["cases"]["l4_case"]["verdict"] == "FAIL", v["cases"]
    md = render_verdict_md(v)

    assert "names_method" in md and "tailored" in md, md
    assert "2/5" in md, md                    # the rate as measured, not a mean
    line = [ln for ln in md.splitlines() if "names_method" in ln][0]
    assert "required" in line.lower(), line
    # An informational question must be visibly distinguishable from a gating one.
    fyi = [ln for ln in md.splitlines() if "cites_paper" in ln][0]
    assert "informational" in fyi.lower(), fyi


def test_a_refused_l4_question_block_never_renders_as_a_rate():
    """Same rule the L2 table follows: a block the gate would not grade must not print
    a confident `4/5`, and a gap must not be mistakable for a pass rate."""
    agg = _l4_agg(_l4_stats(("tailored", 4, 4, True)), rate=0.8)
    v = compile_verdict(_ledger({"l4_case": _entry(
        4, verdict_agg=agg, case_fields=_l4_rubric_case_body(("tailored", True)))}))
    assert v["cases"]["l4_case"]["verdict"] == "UNMEASURED", v["cases"]

    line = [ln for ln in render_verdict_md(v).splitlines()
            if "tailored" in ln and ln.startswith("|")][0]
    rate_cell = line.split("|")[4].strip()
    assert not re.search(r"\d+\s*/\s*\d+", rate_cell), rate_cell
    assert rate_cell.startswith("—") and "answered" in rate_cell, rate_cell


def test_a_dead_l4_question_reads_differently_from_a_non_discriminating_one():
    """0/5 and 2/5 need different responses and currently read identically.

    Dead means the behaviour never appeared — either the skill cannot do it or the
    case is asking for something unreachable. Non-discriminating means it appears
    sometimes, which is a reliability gap in the skill. Carried in the reason, NOT as
    a fourth verdict token: `compile_verdict` buckets into a hardcoded three-key dict,
    so a new token KeyErrors.
    """
    agg = _l4_agg(_l4_stats(("never_once", 0, 5, True), ("sometimes", 2, 5, True),
                            ("solid", 5, 5, True)))
    v = compile_verdict(_ledger({"l4_case": _entry(
        4, verdict_agg=agg, case_fields=_l4_rubric_case_body(
            ("never_once", True), ("sometimes", True), ("solid", True)))}))
    md = render_verdict_md(v)

    dead_line = [ln for ln in md.splitlines()
                 if "never_once" in ln and not ln.startswith("|")][0]
    assert "dead" in dead_line.lower(), dead_line
    weak_line = [ln for ln in md.splitlines()
                 if "sometimes" in ln and not ln.startswith("|")][0]
    assert "2 of 5" in weak_line, weak_line
    assert "dead" not in weak_line.lower(), weak_line
    # A question that met the floor is not named as a problem at all.
    assert not [ln for ln in md.splitlines()
                if "solid" in ln and not ln.startswith("|")], md


def test_green_release_sweep_writes_one_history_row_with_sweep_id_and_rc_sha():
    """The sweep has never written a consolidated HISTORY row — every slot runs
    `runner.py --no-history` and the release writer only emitted verdict files."""
    ledger = _ledger({"a": _entry(1, verdict_agg=_L1_PASS)})
    with _materialised_cases(ledger), tempfile.TemporaryDirectory() as d:
        hist = Path(d) / "HISTORY.md"
        verdict = sweep.compile_verdict(ledger)
        assert verdict["overall"] == "PASS", verdict["overall"]
        sweep._write_release_history(ledger, verdict, "0.6.0", {}, hist_path=hist)

        rows = [ln for ln in hist.read_text().splitlines() if ln.startswith("| 20")]
        assert len(rows) == 1, rows
        assert "[release:v0.6.0]" in rows[0], rows      # version normalised, token exact
        assert "sweep-test" in rows[0], rows
        assert "abc123" in rows[0], rows                # the measured RC commit


def test_a_failing_release_sweep_writes_no_history_row():
    """HISTORY is the trend record. A row for a sweep that did not pass the gate
    would read later as evidence that the version was measured and fine."""
    for agg, expected in ((_L1_FAIL, "FAIL"), (_UNMEASURED, "UNMEASURED")):
        ledger = _ledger({"a": _entry(1, verdict_agg=agg)})
        with _materialised_cases(ledger), tempfile.TemporaryDirectory() as d:
            hist = Path(d) / "HISTORY.md"
            verdict = sweep.compile_verdict(ledger)
            assert verdict["overall"] == expected, verdict["overall"]
            sweep._write_release_history(ledger, verdict, "0.6.0", {}, hist_path=hist)
            assert not hist.exists(), hist.read_text()


def test_release_history_row_uses_the_real_gate_not_a_second_copy():
    """save_history's pass column calls case_gate, so it must be handed the real
    case. Reconstructing rows from the ledger with stripped cases would let HISTORY
    report a pass the release verdict withheld — the drift D9 already fixed once."""
    agg = {"runs_valid": 5, "runs_total": 5, "detected": 5, "severity_ok": 5, "rate": 1.0,
           "rubric_criteria": {"must_hold": {"question": "q?", "required": True,
                                             "passed": 2, "answered": 5, "valid": 5,
                                             "rate": 0.4}}}
    ledger = _ledger({"weak": _entry(2, verdict_agg=agg,
                                     case_fields=_l2_rubric_case_body(("must_hold", True)))})
    with _materialised_cases(ledger), tempfile.TemporaryDirectory() as d:
        hist = Path(d) / "HISTORY.md"
        verdict = sweep.compile_verdict(ledger)
        assert verdict["overall"] == "FAIL", verdict      # 2/5 on a required criterion
        # Force the write to prove the row would agree with the gate anyway.
        sweep._write_release_history(ledger, dict(verdict, overall="PASS"), "0.6.0", {},
                                     hist_path=hist)
        row = [ln for ln in hist.read_text().splitlines() if ln.startswith("| 20")][0]
        assert "| 0/1 |" in row, row      # L2 detect column: gated, not passed


def test_run_case_slots_raises_on_ledger_case_mismatch():
    # A ledger entry's `path` no longer matching the on-disk case (renamed or
    # edited case file mid-sweep) must fail loudly, not silently aggregate
    # against the wrong case.
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        case_entry = _done_case_entry(
            sweep_dir, "renamed_case", 1, {}, [{"correct_method": True}] * 5,
        )
        case_entry["layer"] = 2  # ledger says layer 2; the file on disk says layer 1

        try:
            _run_slots_without_rerunning("renamed_case", case_entry, sweep_dir)
            raised = False
        except ValueError:
            raised = True
        assert raised, "expected a ValueError on ledger/case layer mismatch"


def test_run_one_slot_returns_none_on_crash_with_no_output():
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)

        class _Proc:
            returncode, stderr, stdout = 1, "crashed", ""

        real = scorer.run_subprocess_grouped
        scorer.run_subprocess_grouped = lambda *a, **k: _Proc()
        try:
            result = sweep.run_one_slot("x", 0, "evals/config.yaml", sweep_dir)
        finally:
            scorer.run_subprocess_grouped = real
        assert result is None, result


def test_is_v1_ledger_detects_missing_slots():
    v1 = _ledger({"x": {"path": "evals/cases/layer1/x.yaml", "layer": 1, "status": "pending"}})
    assert sweep._is_v1_ledger(v1) is True
    v2 = _ledger({"x": _entry(1, verdict_agg=_L1_PASS)})
    v2["cases"]["x"]["slots"] = [{"status": "done", "result": {}}]
    assert sweep._is_v1_ledger(v2) is False


def test_reset_abandoned_slots_only_touches_running_cases():
    ledger = _ledger({
        "stuck": _entry(1, status="running", verdict_agg=_L1_PASS),
        "done": _entry(1, status="done", verdict_agg=_L1_PASS),
    })
    touched = sweep._reset_abandoned_slots(ledger)
    assert touched == 1, touched
    assert ledger["cases"]["stuck"]["status"] == "pending", ledger["cases"]["stuck"]
    assert ledger["cases"]["done"]["status"] == "done", ledger["cases"]["done"]


# --- Release preconditions (Package C) ---

def _with_git(stub):
    """Swap sweep._git for a stub; returns a restore callable."""
    real = sweep._git
    sweep._git = stub
    return lambda: setattr(sweep, "_git", real)


def _clean_git(*args):
    return "" if args[0] == "status" else "abc123"


def test_release_refuses_dirty_tree():
    restore = _with_git(lambda *a: " M evals/scorer.py\n M skills/causal-dag/SKILL.md"
                        if a[0] == "status" else "abc123")
    os.environ["EVAL_PYTHON"] = "/tmp/py"
    try:
        problems = sweep.release_preconditions({})
    finally:
        restore()
        os.environ.pop("EVAL_PYTHON", None)
    assert any("dirty" in p for p in problems), problems
    assert any("2 path" in p for p in problems), problems


def test_release_refuses_unset_eval_python():
    """scorer.py:673 falls back to bare 'python3'. On this machine that is the 3.9.6
    system interpreter, not the venv holding every declared dependency."""
    restore = _with_git(_clean_git)
    os.environ.pop("EVAL_PYTHON", None)
    try:
        problems = sweep.release_preconditions({})
    finally:
        restore()
    assert any("EVAL_PYTHON" in p for p in problems), problems


#: The interpreter running these tests — NOT a hardcoded .venv path.
#: `.venv` is gitignored, so it does not exist in a fresh `git worktree`, on CI, or on
#: another machine. Pinning to it made these tests pass only in the original checkout,
#: which the frozen-worktree release procedure would have tripped over immediately.
_VENV_PY = sys.executable
_RELEASE_CFG = "evals/config.release.yaml"


def test_release_passes_when_clean_pinned_and_using_the_release_config():
    restore = _with_git(_clean_git)
    os.environ["EVAL_PYTHON"] = _VENV_PY
    try:
        assert sweep.release_preconditions({}, _RELEASE_CFG) == []
    finally:
        restore()
        os.environ.pop("EVAL_PYTHON", None)


def test_release_refuses_the_untracked_local_config():
    """--config defaults to the gitignored config.yaml, so evidence could be measured
    against settings nobody can inspect afterwards."""
    restore = _with_git(_clean_git)
    os.environ["EVAL_PYTHON"] = _VENV_PY
    try:
        problems = sweep.release_preconditions({}, "evals/config.yaml")
    finally:
        restore()
        os.environ.pop("EVAL_PYTHON", None)
    assert any("config.release.yaml" in p for p in problems), problems


def test_eval_python_validation_rejects_a_nonexistent_interpreter():
    real = os.environ.get("EVAL_PYTHON")
    os.environ["EVAL_PYTHON"] = "/nonexistent/python"
    try:
        problems = sweep.validate_eval_python()
    finally:
        os.environ.pop("EVAL_PYTHON", None)
        if real:
            os.environ["EVAL_PYTHON"] = real
    assert any("does not exist" in p for p in problems), problems


def test_eval_python_validation_rejects_an_interpreter_missing_l3_packages():
    """Importability, not metadata. System Python carries a `causalimpact 0.2.6`
    distribution whose import raises (scipy dropped signal.gaussian), while the venv's
    `pycausalimpact` imports *as* `causalimpact` — metadata lies in both directions."""
    real = os.environ.get("EVAL_PYTHON")
    os.environ["EVAL_PYTHON"] = "python3"      # bare system interpreter
    try:
        problems = sweep.validate_eval_python()
    finally:
        os.environ.pop("EVAL_PYTHON", None)
        if real:
            os.environ["EVAL_PYTHON"] = real
    # Either too old, or missing declared imports — both are disqualifying.
    assert problems, "bare python3 must not qualify as the L3 executor"


def test_dependency_probe_distinguishes_wheel_payloads_from_imports(tmp_path, monkeypatch):
    def distribution(name, files, top_level=None):
        metadata = f"{name.replace('-', '_')}-1.0.dist-info"
        files = dict(files)
        files[f"{metadata}/METADATA"] = f"Name: {name}\nVersion: 1.0\n"
        if top_level is not None:
            files[f"{metadata}/top_level.txt"] = top_level
        files[f"{metadata}/RECORD"] = "".join(f"{path},,\n" for path in files)
        for relative, content in files.items():
            path = tmp_path / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)

    distribution("probe-wheel", {
        "probe_alias/__init__.py": "",
        "probe_alias.libs/libsupport.so": "",
        "probe_namespace/portion.py": "",
        "probe_module.py": "",
    })
    distribution("probe-top-level", {
        "probe_top_alias.py": "",
        "probe_unlisted/__init__.py": "raise ImportError('not a declared import')",
    }, top_level="probe_top_alias\n")
    distribution("probe-broken", {
        "probe_healthy/__init__.py": "",
        "probe_broken/__init__.py": "raise ImportError('deliberate regression fixture')",
    })
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    monkeypatch.setenv("EVAL_PYTHON", sys.executable)
    monkeypatch.setattr(sweep, "_declared_python_packages",
                        lambda: ["probe-wheel", "probe-top-level", "probe-broken"])
    monkeypatch.setattr(sweep, "_r_requires", lambda path: [])

    assert sweep._declared_dependency_versions()["python"] == {
        "probe-wheel": {"dist": "1.0", "modules": {
            "probe_alias": True, "probe_namespace": True, "probe_module": True,
        }, "importable": True},
        "probe-top-level": {"dist": "1.0", "modules": {
            "probe_top_alias": True,
        }, "importable": True},
        "probe-broken": {"dist": "1.0", "modules": {
            "probe_healthy": True, "probe_broken": False,
        }, "importable": False},
    }


def test_dependency_probe_resolves_real_import_names():
    """Import names come from each distribution's own metadata, never guessed from the
    distribution name. This repo's signature bug is that mismatch: distribution
    `pycausalimpact` provides module `causalimpact`, and a *different* distribution
    literally named `causalimpact` also exists. Guessing reports healthy packages as
    broken (scikit-learn -> `scikit_learn`) and broken ones as healthy."""
    real = os.environ.get("EVAL_PYTHON")
    os.environ["EVAL_PYTHON"] = _VENV_PY
    try:
        probed = sweep._declared_dependency_versions()["python"]
    finally:
        os.environ.pop("EVAL_PYTHON", None)
        if real:
            os.environ["EVAL_PYTHON"] = real

    if "error" in probed:
        return  # venv unavailable in this environment; nothing to assert
    assert probed["pycausalimpact"]["modules"] == {"causalimpact": True}, \
        probed["pycausalimpact"]
    assert "sklearn" in probed["scikit-learn"]["modules"], probed["scikit-learn"]
    broken = {k: v for k, v in probed.items()
              if isinstance(v, dict) and not v.get("importable")}
    assert not broken, f"declared packages falsely reported unimportable: {broken}"


def test_probe_reports_discoverable_but_unimportable_as_not_importable():
    """`importable` must mean it imports, not that find_spec found something. System
    Python can FIND causalimpact while importing it raises — the exact case the field
    exists to catch, and the one find_spec gets wrong."""
    probe_src = None
    real = os.environ.get("EVAL_PYTHON")
    os.environ["EVAL_PYTHON"] = _VENV_PY
    try:
        # A module that exists on disk but raises on import.
        with tempfile.TemporaryDirectory() as d:
            broken = Path(d) / "brokenmod.py"
            broken.write_text("raise ImportError('deliberately broken')\n")
            probe = (
                "import json, sys, importlib\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import importlib.util as u\n"
                "found = u.find_spec('brokenmod') is not None\n"
                "try:\n"
                "    importlib.import_module('brokenmod'); imported = True\n"
                "except Exception: imported = False\n"
                "print(json.dumps({'found': found, 'imported': imported}))\n"
            )
            out = subprocess.run([_VENV_PY, "-c", probe, d],
                                 capture_output=True, text=True, timeout=120)
            probe_src = json.loads(out.stdout.strip())
    finally:
        os.environ.pop("EVAL_PYTHON", None)
        if real:
            os.environ["EVAL_PYTHON"] = real

    assert probe_src["found"] is True, "precondition: the module must be discoverable"
    assert probe_src["imported"] is False, "precondition: importing it must fail"
    # The production probe uses import_module, so it classifies this as unimportable.
    assert "importlib.import_module(m)" in inspect.getsource(
        sweep._declared_dependency_versions), \
        "the dependency probe must really import, not just find_spec"


def test_content_digest_follows_the_config_actually_loaded():
    """Hashing config.release.yaml unconditionally meant a run could load config.yaml
    and fingerprint a file it never read."""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "evals").mkdir(parents=True)
        a, b = root / "evals" / "cfg_a.yaml", root / "evals" / "cfg_b.yaml"
        a.write_text("model: one\n")
        b.write_text("model: two\n")
        real = sweep.REPO_ROOT
        sweep.REPO_ROOT = root
        try:
            assert sweep._content_digest("evals/cfg_a.yaml") != \
                   sweep._content_digest("evals/cfg_b.yaml")
            assert sweep._content_digest(None) != sweep._content_digest("evals/cfg_a.yaml")
        finally:
            sweep.REPO_ROOT = real


def test_measurement_keys_cover_the_new_provenance():
    """A clean tree is not proof the fingerprint held: committing mid-sweep leaves the
    tree clean and moves the commit. Everything that shapes a measurement must be
    compared, not just the code."""
    for key in ("interpreters", "dependencies", "manifests", "config_path",
                "model_alias_invoked", "content_sha256"):
        assert key in sweep.MEASUREMENT_KEYS, key
    assert "gate_sha256" not in sweep.MEASUREMENT_KEYS, \
        "a corrected gate is what --recompile exists to apply"
    base = _ledger({})["fingerprint"]
    assert "interpreters" in fingerprint_mismatch(
        base, {**base, "interpreters": {"eval_python": "3.9.6"}})


def test_local_sweep_is_unaffected_by_release_preconditions():
    """A dirty tree is the normal debugging mode and must keep working locally —
    the gate applies only when --release-verdict asks for evidence."""
    restore = _with_git(lambda *a: " M x.py" if a[0] == "status" else "abc")
    try:
        assert sweep.release_preconditions({}), "should block a release"
    finally:
        restore()
    # compile_verdict is what a local sweep uses, and it never consults the gate.
    v = compile_verdict(_ledger({"a": _entry(1, verdict_agg=_L1_PASS)}))
    assert v["overall"] == "PASS", v


# --- Fingerprint: measurement vs gate (Package C) ---

def test_gate_digest_changes_with_thresholds_only():
    a = sweep._gate_digest({"thresholds": {"layer1": {"accuracy": 0.8}}})
    b = sweep._gate_digest({"thresholds": {"layer1": {"accuracy": 0.7}}})
    assert a != b, "threshold change must move the gate digest"
    assert a == sweep._gate_digest({"thresholds": {"layer1": {"accuracy": 0.8}}})


def test_gate_digest_covers_the_whole_gate_not_just_its_entry_point():
    """case_gate calls _meets and _threshold but does not define them. Hashing only
    case_gate left the comparison logic and the epsilon outside the digest — changing
    _GATE_EPS provably did not move it, which voids the before/after claim recompile
    stamps."""
    import runner
    baseline = sweep._gate_digest({})

    real_eps = runner._GATE_EPS
    runner._GATE_EPS = 0.5          # would silently reclassify every borderline case
    try:
        assert sweep._gate_digest({}) != baseline, \
            "_GATE_EPS must be part of the gate digest"
    finally:
        runner._GATE_EPS = real_eps

    real_meets = runner._meets
    runner._meets = lambda v, t: True   # a gate that passes everything
    try:
        assert sweep._gate_digest({}) != baseline, \
            "_meets must be part of the gate digest"
    finally:
        runner._meets = real_meets

    assert sweep._gate_digest({}) == baseline, "digest must be stable once restored"


def test_gate_digest_covers_the_rubric_accessor_and_the_ledger_case_loader():
    """Package F put two more inputs behind the gate.

    `l2_rubric` decides which criteria exist and `_load_ledger_case` fetches the
    contract compile_verdict grades against. Both are hashed elsewhere, but only
    under MEASUREMENT keys that --recompile never rebuilds, so leaving them out
    here voids the same before/after claim _GATE_EPS once voided.

    Rebinds `runner.l2_rubric`, not `scorer.l2_rubric`: they are the same object,
    but case_gate resolves the name in runner's namespace, and hashing the other
    binding would miss exactly this change.
    """
    import runner
    baseline = sweep._gate_digest({})

    real_rubric = runner.l2_rubric
    runner.l2_rubric = lambda case: []      # a gate that can find no criteria
    try:
        assert sweep._gate_digest({}) != baseline, \
            "l2_rubric must be part of the gate digest"
    finally:
        runner.l2_rubric = real_rubric

    real_status = runner.criterion_status
    runner.criterion_status = lambda crit, n: ("ok", 1.0)   # everything complete
    try:
        assert sweep._gate_digest({}) != baseline, \
            "criterion_status must be part of the gate digest"
    finally:
        runner.criterion_status = real_status

    real_loader = sweep._load_ledger_case
    sweep._load_ledger_case = lambda name, entry: {"layer": 2}   # stripped contract
    try:
        assert sweep._gate_digest({}) != baseline, \
            "_load_ledger_case must be part of the gate digest"
    finally:
        sweep._load_ledger_case = real_loader

    assert sweep._gate_digest({}) == baseline, "digest must be stable once restored"


def test_gate_digest_covers_the_required_criterion_contract():
    """Which criteria are required is a decision rule, not just an input.

    Demoting one changes what PASS means while leaving every hashed function byte
    identical, so the normalized (id, required) contract is part of the digest.
    Rewording a question is a measurement change and must NOT move it.
    """
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "c.yaml"

        def write(required, question):
            path.write_text(yaml.safe_dump(
                {"name": "c", "layer": 2, "expected": {"must_flag": []},
                 "rubric": [{"id": "must_hold", "question": question,
                             "required": required}]}))
            return sweep._gate_digest({}, [path])

        gating = write(True, "Does it hold?")
        assert write(False, "Does it hold?") != gating, \
            "demoting a required criterion must move the gate digest"
        assert write(True, "Reworded entirely?") == gating, \
            "question wording is measurement, not gate policy"

        # A case with no L2 rubric contributes nothing, so unrelated cases cannot
        # perturb the hash.
        other = Path(d) / "l1.yaml"
        other.write_text(yaml.safe_dump({"name": "l1", "layer": 1}))
        assert sweep._gate_digest({}, [path, other]) == write(True, "Does it hold?")


def test_gate_digest_covers_the_l4_rubric_contract():
    """T2.5. Once the L4 gate holds each question to a floor, the set of questions
    and which of them are required IS the decision rule, exactly as for L2.

    Without this, adding a question or demoting one to informational would change
    what PASS means while every hashed function stayed byte identical — Package F
    finding #5, repeated on the other gating layer. Rewording is measurement and
    must NOT move it, so the digest keeps saying what it means: this is the rule,
    `cases_sha256` is the wording.
    """
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "c.yaml"

        def write(entries):
            path.write_text(yaml.safe_dump(
                {"name": "c", "layer": 4, "rubric": {"pedagogy": entries}}))
            return sweep._gate_digest({}, [path])

        one = [{"id": "explains_why", "question": "Does it explain why?",
                "required": True}]
        gating = write(one)

        assert write([{**one[0], "required": False}]) != gating, \
            "demoting an L4 question to informational must move the gate digest"
        assert write([{**one[0], "question": "Reworded entirely?"}]) == gating, \
            "L4 question wording is measurement, not gate policy"
        assert write(one + [{"id": "names_a_method", "question": "Which method?",
                             "required": True}]) != gating, \
            "adding an L4 question changes what PASS means"
        assert write([{**one[0], "id": "explains_the_why"}]) != gating, \
            "renaming an L4 question id re-points every stored answer"

        # A case from another layer contributes nothing, so unrelated cases cannot
        # perturb the hash. `write` is called first: it rewrites `path`, and the
        # comparison has to be against that content, not the last id tried above.
        restored = write(one)
        other = Path(d) / "l1.yaml"
        other.write_text(yaml.safe_dump({"name": "l1", "layer": 1}))
        assert sweep._gate_digest({}, [path, other]) == restored


def test_extra_harness_files_leave_an_ordinary_sweep_untouched():
    """A diagnostic module must not enter the release fingerprint.

    `harness_sha256` is a resume key, so folding `regrade.py` into `_HARNESS_FILES`
    would make every unrelated sweep's fingerprint depend on a module that grades
    nothing — and invalidate resume for runs that never used it. The extra files
    are opt-in per caller, and the default has to be provably inert.
    """
    paths = [str(p) for p in sorted(Path("evals/cases/layer4").glob("*.yaml"))[:2]]
    base = sweep.build_fingerprint({}, paths, None, None)
    same = sweep.build_fingerprint({}, paths, None, None, extra_harness_files=())
    assert same["harness_sha256"] == base["harness_sha256"], \
        "the default must be byte-identical to the pre-change behaviour"

    extra = sweep.build_fingerprint({}, paths, None, None,
                                    extra_harness_files=("scorer.py",))
    assert extra["harness_sha256"] != base["harness_sha256"], \
        "an extra hashed file must move the harness digest"
    # Only the harness digest may move. Everything else describes the same tree,
    # and a caller opting into an extra file is not declaring a different one.
    assert extra["cases_sha256"] == base["cases_sha256"]
    assert extra["gate_sha256"] == base["gate_sha256"], \
        "hashing more harness code must not touch the decision rule"


def test_gate_digest_excluded_from_resume_drift():
    """--recompile exists to re-apply a corrected gate to existing measurements, so a
    changed gate must not block resume the way changed measurement inputs do."""
    base = _ledger({})["fingerprint"]
    assert fingerprint_mismatch(base, {**base, "gate_sha256": "different"}) == []


def test_resume_rejects_changed_skill_content():
    """skills/references/templates ARE the system prompt. Editing one mid-sweep changes
    what is being measured, and the commit hash will not move while the tree is dirty."""
    base = _ledger({})["fingerprint"]
    assert "content_sha256" in fingerprint_mismatch(
        base, {**base, "content_sha256": "edited"})


def test_content_digest_is_independent_of_checkout_location():
    """The frozen-worktree release procedure measures identical content at a different
    absolute path. Hashing absolute paths made that produce a different digest, silently
    defeating the very procedure it was meant to support."""
    def _build(root: Path):
        (root / "skills" / "causal-dag").mkdir(parents=True)
        (root / "skills" / "causal-dag" / "SKILL.md").write_text("# same content\n")
        (root / "references").mkdir()
        (root / "references" / "lessons.md").write_text("lesson\n")

    real = sweep.REPO_ROOT
    try:
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            root_a, root_b = Path(a), Path(b)
            _build(root_a)
            _build(root_b)
            sweep.REPO_ROOT = root_a
            digest_a = sweep._content_digest()
            sweep.REPO_ROOT = root_b
            digest_b = sweep._content_digest()
    finally:
        sweep.REPO_ROOT = real
    assert digest_a == digest_b, "identical content at two roots must digest identically"


def test_gate_digest_covers_the_verdict_rollup():
    """compile_verdict assigns UNMEASURED and owns the overall rollup (any FAIL -> FAIL),
    so it decides verdicts as much as case_gate does. Replacing it wholesale previously
    left the digest byte-identical."""
    baseline = sweep._gate_digest({})
    real = sweep.compile_verdict
    sweep.compile_verdict = lambda ledger: {"overall": "PASS"}
    try:
        assert sweep._gate_digest({}) != baseline, \
            "the rollup rule must be part of the gate digest"
    finally:
        sweep.compile_verdict = real
    assert sweep._gate_digest({}) == baseline


def test_content_digest_notices_an_edited_skill():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "skills" / "causal-dag").mkdir(parents=True)
        skill = root / "skills" / "causal-dag" / "SKILL.md"
        skill.write_text("# original")
        real = sweep.REPO_ROOT
        sweep.REPO_ROOT = root
        try:
            before = sweep._content_digest()
            skill.write_text("# edited")
            after = sweep._content_digest()
        finally:
            sweep.REPO_ROOT = real
        assert before != after, "editing a SKILL.md must move content_sha256"


def test_eval_framework_version_is_0_4_0():
    text = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text()
    project = re.search(r"(?ms)^\[project\]\s*(.*?)(?=^\[|\Z)", text)
    assert project, "pyproject.toml is missing [project]"
    version = re.search(r'^version\s*=\s*"([^"]+)"', project.group(1), re.MULTILINE)
    assert version, "pyproject.toml [project] is missing version"
    assert version.group(1) == "0.4.0"


def test_declared_packages_excludes_the_project_version_string():
    """A loose whole-file regex must not record the project version as a package."""
    names = sweep._declared_python_packages()
    assert names, "expected some declared packages"
    assert not any(n[0].isdigit() for n in names), names
    assert not any(n.startswith("everyday-causal-skills") for n in names), names


# --- Non-destructive recompile + release verdict (Package C) ---

def test_release_verdict_writes_both_formats():
    v = compile_verdict(_ledger({"a": _entry(1, verdict_agg=_L1_PASS)}))
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "evals" / "results").mkdir(parents=True)
        real = sweep.REPO_ROOT
        sweep.REPO_ROOT = root
        try:
            sweep._write_release_verdict(v, "0.6.0")  # bare version gets the v
        finally:
            sweep.REPO_ROOT = real
        md = root / "evals" / "results" / "verdict-v0.6.0.md"
        js = root / "evals" / "results" / "verdict-v0.6.0.json"
        assert md.exists() and js.exists(), sorted(p.name for p in (root / "evals" / "results").iterdir())
        assert json.loads(js.read_text())["overall"] == "PASS"


def test_recompile_cannot_produce_a_release_verdict():
    """A recompile re-decides a measurement it did not take, from a ledger under the
    gitignored evals/results/sweep-*/ — an unsigned, editable local file that nothing
    authenticates. Validating its self-reported provenance would prove nothing and would
    still permit lowering a threshold after seeing the outcome (see the local-diagnostic
    test below, which does exactly that). So the flags are mutually exclusive, and the
    refusal must happen before ANY file is written."""
    with tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        ledger_path = sweep_dir / "ledger.json"
        save_ledger(_ledger({"a": _entry(1, verdict_agg=_L1_PASS)}), ledger_path)

        results = Path(d) / "results"
        results.mkdir()
        real_root, real_argv = sweep.REPO_ROOT, sys.argv
        sweep.REPO_ROOT = Path(d)
        sys.argv = ["sweep.py", "--recompile", str(ledger_path),
                    "--release-verdict", "v9.9.9", "--skip-preflight"]
        try:
            code = sweep.main()
        finally:
            sweep.REPO_ROOT, sys.argv = real_root, real_argv

    assert code != 0, "combining the flags must fail"
    # Neither artifact may exist: not the release verdict, not even a recompiled sibling.
    assert not (results / "verdict-v9.9.9.md").exists()
    assert not (results / "verdict-v9.9.9.json").exists()
    assert not (sweep_dir / "verdict-recompiled-1.json").exists(), \
        "must refuse before writing anything"


def test_recompile_never_overwrites_and_numbers_each_run():
    """Exercises recompile_verdict itself as a LOCAL DIAGNOSTIC. Note this test lowers a
    threshold so a FAIL becomes PASS with no new measurement — which is precisely why a
    recompile may never become release evidence. The original verdict.json must survive,
    and a second recompile must not clobber the first."""
    borderline = _entry(1, verdict_agg={"runs_valid": 5, "runs_total": 5,
                                        "accuracy": 0.75, "false_positives": 0,
                                        "rate": 0.75})
    ledger = _ledger({"borderline": borderline})
    # recompile_verdict reads the ledger back off disk, so the cases must be
    # materialised (and their paths rewritten) before it is saved.
    with _materialised_cases(ledger), tempfile.TemporaryDirectory() as d:
        sweep_dir = Path(d)
        ledger_path = sweep_dir / "ledger.json"
        save_ledger(ledger, ledger_path)

        original = sweep_dir / "verdict.json"
        original.write_text('{"overall": "ORIGINAL"}')

        # Default threshold (0.8) fails 0.75.
        v1, md1 = sweep.recompile_verdict(ledger_path, {})
        assert v1["overall"] == "FAIL", v1["overall"]

        # A corrected gate flips it, with no models re-run.
        v2, md2 = sweep.recompile_verdict(ledger_path, {"thresholds": {"layer1": {"accuracy": 0.7}}})
        assert v2["overall"] == "PASS", v2["overall"]
        assert v2["measurement_unchanged"] is True

        assert md1.name == "verdict-recompiled-1.md", md1
        assert md2.name == "verdict-recompiled-2.md", md2
        assert md1.exists() and md2.exists()
        assert json.loads(original.read_text())["overall"] == "ORIGINAL", \
            "recompile must not overwrite the original verdict"
        assert v2["gate_sha256_after"] != v1["gate_sha256_after"], \
            "a changed gate must be visible in the recompiled verdict"
        assert v2["source_ledger_sha256"] == v1["source_ledger_sha256"], \
            "same measurement, so the ledger hash must match"
        assert v1["thresholds_source"] == "ledger", v1["thresholds_source"]
        assert v2["thresholds_source"] == "config", v2["thresholds_source"]


def test_recompile_marks_its_output_stale_when_the_ledger_predates_the_tree():
    """`--recompile` is the one path that regenerates verdict markdown from an old
    measurement, and the file it writes reads exactly like a freshly measured one.

    That is the shape of the 2026-08-04 mistake: a verdict for `3bf5738` read as a
    statement about HEAD. The regenerated file has to carry the warning on its face,
    because the person reading it will not independently check a fingerprint.
    """
    ledger = _ledger({"a": _entry(1, verdict_agg=_L1_PASS)})
    with _materialised_cases(ledger), tempfile.TemporaryDirectory() as d:
        ledger_path = Path(d) / "ledger.json"
        save_ledger(ledger, ledger_path)
        _, md_path = sweep.recompile_verdict(ledger_path, {})
        md = md_path.read_text()
    assert "STALE" in md.upper(), md
    assert "cases_sha256" in md, md


def test_recompile_of_a_current_ledger_carries_no_stale_warning():
    """Discriminating half: recompiling a ledger whose fingerprint still matches the
    tree is a legitimate re-grade of a live measurement, and must not be labelled."""
    ledger = _ledger({"a": _entry(1, verdict_agg=_L1_PASS)})
    with _materialised_cases(ledger), tempfile.TemporaryDirectory() as d:
        ledger_path = Path(d) / "ledger.json"
        # Stamp the ledger with the fingerprint the tree actually has right now.
        ledger["fingerprint"] = sweep.build_fingerprint(
            {}, [str(sweep.REPO_ROOT / e["path"]) for e in ledger["cases"].values()],
            None, None)
        save_ledger(ledger, ledger_path)
        _, md_path = sweep.recompile_verdict(ledger_path, {})
        md = md_path.read_text()
    assert "stale" not in md.lower(), md


def test_recompile_records_which_thresholds_it_applied():
    """compile_verdict reads ledger['thresholds'], so a config threshold only takes
    effect if recompile substitutes it. Silently ignoring one would stamp a gate hash
    describing a gate that never ran."""
    ledger = _ledger({"a": _entry(1, verdict_agg=_L1_PASS)})
    ledger["thresholds"] = {"layer1": {"accuracy": 0.5}}
    with _materialised_cases(ledger), tempfile.TemporaryDirectory() as d:
        ledger_path = Path(d) / "ledger.json"
        save_ledger(ledger, ledger_path)

        v_ledger, _ = sweep.recompile_verdict(ledger_path, {})
        assert v_ledger["thresholds_applied"] == {"layer1": {"accuracy": 0.5}}

        v_cfg, _ = sweep.recompile_verdict(
            ledger_path, {"thresholds": {"layer1": {"accuracy": 0.99}}})
        assert v_cfg["thresholds_applied"] == {"layer1": {"accuracy": 0.99}}
        assert v_cfg["overall"] == "FAIL", "0.95 accuracy must fail a 0.99 bar"


# --- Validator warnings reach preflight (Package C) ---

def test_warn_tree_is_the_only_implementation():
    """sweep's preflight and validate_cases' main must not grow separate copies —
    that drift is exactly what made save_history disagree with case_gate."""
    from validate_cases import warn_case, warn_tree
    with tempfile.TemporaryDirectory() as d:
        cases = Path(d) / "layer2"
        cases.mkdir(parents=True)
        case = cases / "x.yaml"
        case.write_text(
            "name: x\ndescription: d\nlayer: 2\nskill: causal-dag\n"
            "user_message: u\nbogus_key: 1\nexpected:\n  must_flag: []\n")
        flat = warn_tree(Path(d))
        direct = warn_case(case)
    assert direct, "expected a dead-metadata warning"
    assert len(flat) == len(direct), (flat, direct)
    assert all(str(case) in line for line in flat), flat
    assert any("bogus_key" in line for line in flat), flat


def _run_all():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"FAIL {fn.__name__}: {e}")
    print(f"\n{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)


# --- run_wave: bounded release fail-fast ---

_DONE_PATCH_TEMPLATE = {
    "slots": [], "aggregate": {}, "invalid_reasons": [],
    "runs_valid": 5, "runs_total": 5, "error": None,
}


def test_run_wave_release_fail_fast_never_submits_queued_cases():
    # Bounded-scheduling guarantee: once a release sweep measures a genuine
    # FAIL, a case that was never yet handed to a worker must not start —
    # not just "probably won't". workers=2, 5 cases: the first case fails
    # near-instantly; the rest each sleep long enough that, under the old
    # eager-submit-everything design, more than 2 would have been dispatched
    # before the coordinator could react. Only the 2 already-in-flight may
    # ever run.
    calls = {"n": 0}
    lock = threading.Lock()

    def fake_run_case_slots(name, case_entry, config_path, sweep_dir, runs, thresholds,
                            checkpoint_slot=None):
        with lock:
            calls["n"] += 1
        if name == "a":
            return {"status": "done", "verdict": "FAIL", **_DONE_PATCH_TEMPLATE}
        time.sleep(0.1)
        return {"status": "done", "verdict": "PASS", **_DONE_PATCH_TEMPLATE}

    real = sweep.run_case_slots
    sweep.run_case_slots = fake_run_case_slots
    try:
        with tempfile.TemporaryDirectory() as d:
            sweep_dir = Path(d)
            ledger_path = sweep_dir / "ledger.json"
            names = ["a", "b", "c", "d", "e"]
            ledger = _ledger({n: _entry(1, status="pending", verdict_agg=None) for n in names})

            fail_fast = sweep.run_wave(ledger, names, "evals/config.yaml", sweep_dir,
                                       ledger_path, workers=2, release=True)
        assert fail_fast is True, fail_fast
        assert calls["n"] == 2, calls  # only a and b — c, d, e never submitted
        assert ledger["cases"]["c"]["status"] != "done", ledger["cases"]["c"]
    finally:
        sweep.run_case_slots = real


def test_run_wave_diagnostic_sweep_ignores_fail_fast():
    # release=False (a plain diagnostic sweep) must run every case regardless
    # of an earlier FAIL — fail-fast is a release-only budget saver.
    calls = {"n": 0}
    lock = threading.Lock()

    def fake_run_case_slots(name, case_entry, config_path, sweep_dir, runs, thresholds,
                            checkpoint_slot=None):
        with lock:
            calls["n"] += 1
        verdict = "FAIL" if name == "a" else "PASS"
        return {"status": "done", "verdict": verdict, **_DONE_PATCH_TEMPLATE}

    real = sweep.run_case_slots
    sweep.run_case_slots = fake_run_case_slots
    try:
        with tempfile.TemporaryDirectory() as d:
            sweep_dir = Path(d)
            ledger_path = sweep_dir / "ledger.json"
            names = ["a", "b", "c"]
            ledger = _ledger({n: _entry(1, status="pending", verdict_agg=None) for n in names})

            fail_fast = sweep.run_wave(ledger, names, "evals/config.yaml", sweep_dir,
                                       ledger_path, workers=2, release=False)
        assert fail_fast is False, fail_fast
        assert calls["n"] == 3, calls
    finally:
        sweep.run_case_slots = real


if __name__ == "__main__":
    _run_all()


def test_selected_l3_preflight_reports_unloadable_diagnostics(tmp_path):
    paths = []
    for lang in ("python", "r"):
        path = tmp_path / f"{lang}.yaml"
        path.write_text(f"language: {lang}\nrequires: [missing_{lang}_diagnostic]\n")
        paths.append(path)
    problems = " ".join(sweep.validate_l3_dependencies(paths))
    for lang in ("python", "r"):
        assert f"missing_{lang}_diagnostic" in problems
    assert not sweep.validate_l3_dependencies([])


def test_r_preflight_uses_the_executor_selected_by_the_scorer(tmp_path, monkeypatch):
    path = tmp_path / "r.yaml"
    path.write_text("language: r\nrequires: [stats]\n")
    monkeypatch.setenv("EVAL_RSCRIPT", str(tmp_path / "absent-Rscript"))
    assert "absent-Rscript" in " ".join(sweep.validate_l3_dependencies([path]))
    assert sweep._executor_versions()["rscript"] == "unknown"
