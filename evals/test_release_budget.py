"""Offline checks for the release forecast and bounded worker dispatch."""
import json
import os
import subprocess
import time
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_budget
import sweep
from test_codex_transport import codex_runtime as codex_runtime


def test_remaining_case_loads_drive_both_launch_order_and_forecast():
    ledger = {"cases": {
        name: {"status": "pending" if count else "done",
               "slots": [{"status": "pending"}] * count + [{"status": "done"}] * (5 - count)}
        for name, count in (("small", 1), ("medium", 3), ("large", 5), ("complete", 0))
    }}
    timings = {"small": 30, "medium": 20, "large": 16}
    assert release_budget.launch_order(ledger, timings) == ["large", "medium", "small"]
    # One worker gets 80 seconds, the other gets 60 + 30. Allow 15% overhead.
    assert release_budget.estimate_seconds(ledger, timings, 2) == pytest.approx(103.50)
    assert release_budget.estimate_seconds(ledger, timings, 1) == pytest.approx(195.50)


@pytest.mark.parametrize("timing", [None, 0, -1, float("nan"), float("inf")])
def test_missing_or_unusable_timings_require_review_only_for_open_slots(timing):
    slot = {"status": "pending"}
    ledger = {"cases": {"new": {"status": "pending", "slots": [slot]}}}
    timings = {"new": timing} if timing is not None else {}
    assert release_budget.estimate_seconds(ledger, timings, 1) is None
    slot["status"] = "done"  # Interrupted before aggregation.
    assert release_budget.estimate_seconds(ledger, timings, 1) == 0
    assert release_budget.launch_order(ledger, timings) == ["new"]


def test_default_two_hour_limit_refuses_unknown_and_excess_without_exception():
    assert release_budget.refusal(7190) is None
    for estimate in (None, 7191, 8000):
        assert release_budget.refusal(estimate)
        assert release_budget.refusal(estimate, override=True) is None
    assert release_budget.refusal(8000, 8100) is None


def test_cutoff_interrupts_the_fake_provider_and_reaps_its_worker(codex_runtime, tmp_path):
    codex_runtime["scenario"].write_text(json.dumps({"kind": "timeout"}))
    result = sweep.run_one_slot("dag_frontdoor", 0, "evals/config.release.yaml", tmp_path,
                                deadline=time.monotonic() + 1)
    assert result is None
    records = [json.loads(line) for line in codex_runtime["log"].read_text().splitlines()]
    assert any(record.get("method") == "turn/interrupt" for record in records)
    for record in records:
        if "profile" in record:
            assert not Path(record["profile"]).exists()
        for key in ("pid", "worker"):
            if key in record:
                with pytest.raises(ProcessLookupError):
                    os.kill(record[key], 0)


def test_paused_wave_saves_completed_slots_and_resumes_only_missing_work(tmp_path, monkeypatch):
    ledger = {"runs_per_case": 5, "thresholds": {}, "cases": {}}
    path = tmp_path / "ledger.json"
    first, second = "ab_test_large_sample", "conditionally_random_merged_tests"
    for name in (first, second):
        case, = sweep.runner.collect_cases(case_name=name)
        ledger["cases"][name] = {
            "path": str(case), "layer": 1, "status": "pending", "attempts": 0,
            "slots": [{"status": "pending", "result": None} for _ in range(5)],
        }
    now = 0
    calls = []

    def worker(cmd, timeout, cwd):
        nonlocal now
        out = Path(cmd[cmd.index("--json-out") + 1])
        calls.append((out.stem, timeout))
        if timeout < 2:
            now += timeout
            raise subprocess.TimeoutExpired(cmd, timeout)
        now += 2
        name = cmd[cmd.index("--case") + 1]
        case = sweep.runner.load_case(ledger["cases"][name]["path"])
        answers = [True] * len(case["expected"]["rubric"])
        result = {"scores": {"correct_method": True, "accuracy": 1.0, "rubric_scores": answers,
                             "false_positives": []}, "tokens": {"input": 1, "output": 1}}
        out.write_text(json.dumps({"cases": [{"name": name,
                                               "run_records": [result]}]}))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep, "time", SimpleNamespace(monotonic=lambda: now))
    monkeypatch.setattr(sweep.scorer, "run_subprocess_grouped", worker)
    assert not sweep.run_wave(ledger, list(ledger["cases"]), "", tmp_path, path, 1,
                              release=True, deadline=3)
    assert calls == [(f"case-{first}-slot0", 3), (f"case-{first}-slot1", 1)]
    paused = sweep.load_ledger(path)
    assert paused["cases"][first]["slots"][0]["status"] == "done"
    assert paused["cases"][second]["status"] == "pending"
    assert paused["cases"][second]["attempts"] == 0
    assert not sweep.run_wave(paused, list(paused["cases"]), "", tmp_path, path, 1,
                              release=True, deadline=40)
    assert calls[2] == (f"case-{first}-slot1", 37)
    assert len(calls) == 11
    assert all(case["verdict"] == "PASS" for case in sweep.load_ledger(path)["cases"].values())


def test_canaries_share_the_deadline_including_retries_and_backoff(monkeypatch):
    now = 10
    calls = []

    def provider(prompt, config, *, label, timeout, **kwargs):
        nonlocal now
        calls.append((label, timeout))
        now += 4
        if label == "CANARY":
            return '{"answers":[true,false]}', {}
        return "", {}

    config = {"backend": "codex-cli", "judge": {"timeout": 120}}
    monkeypatch.setattr(sweep, "time", SimpleNamespace(monotonic=lambda: now))
    monkeypatch.setattr(sweep.scorer, "invoke_codex", provider)
    with pytest.raises(TimeoutError):
        sweep.preflight_canaries(config, deadline=20)
    assert calls == [("CANARY", 10), ("SKILL CANARY", 6)]
    assert config["judge"] == {"timeout": 120}
    with pytest.raises(TimeoutError):
        sweep.preflight_canaries(config, deadline=18)
    assert len(calls) == 2


def test_preflight_cutoff_on_final_attempt_pauses_before_skill(monkeypatch):
    now = 0
    calls = []

    def provider(prompt, config, **kwargs):
        nonlocal now
        calls.append(kwargs["label"])
        now += 2
        return '{"answers":[true,false]}', {}

    monkeypatch.setattr(sweep, "time", SimpleNamespace(monotonic=lambda: now))
    monkeypatch.setattr(sweep.scorer, "invoke_codex", provider)
    with pytest.raises(TimeoutError):
        sweep.preflight_canaries({"backend": "codex-cli"}, attempts=1, deadline=2)
    assert calls == ["CANARY"]
