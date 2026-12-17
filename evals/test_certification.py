"""Release commands against a two-case checkout and the fake Codex protocol."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

import sweep
from test_codex_transport import codex_runtime as codex_runtime
from test_reuse import pin, sample as sample

OLD = "no_trigger_correlation"
NEW = "no_trigger_data_cleaning"
RESULTS = Path("evals/results")


@pytest.fixture
def candidate(sample, codex_runtime, tmp_path, monkeypatch, request):
    first = getattr(request, "param", OLD)
    _, _, saved = sample(first)
    path, sha = pin(tmp_path / "source.json", saved)
    inventory = tmp_path / "history.sha256"
    inventory.write_text(f"{sha}  {path.name}\n")
    digest = hashlib.sha256(inventory.read_bytes()).hexdigest()
    root = tmp_path / "rc"
    cases = root / "evals/cases/layer0"
    cases.mkdir(parents=True)
    (root / "skills").symlink_to(sweep.REPO_ROOT / "skills")
    for name in (first, NEW):
        (cases / f"{name}.yaml").symlink_to(sweep.REPO_ROOT / "evals/cases/layer0" / f"{name}.yaml")
    for file in Path("evals").iterdir():
        if file == Path(sweep.RELEASE_CONFIG):
            (root / file).write_bytes(file.read_bytes())
        elif file.is_file():
            (root / file).symlink_to(file.resolve())
    git = subprocess.check_output(["git", "rev-parse", "--absolute-git-dir"], text=True)
    monkeypatch.setenv("GIT_DIR", git.strip())
    monkeypatch.setenv("EVAL_PYTHON", sys.executable)
    monkeypatch.chdir(root)
    monkeypatch.setattr(sweep, "REPO_ROOT", root)

    def cli(*args):
        monkeypatch.setattr(sys, "argv", ["sweep.py", "--config", sweep.RELEASE_CONFIG, *map(str, args)])
        return sweep.main()
    return cli, inventory, digest


def test_plan_needs_no_account_and_creates_no_measurements(candidate, codex_runtime, capsys):
    cli, inventory, digest = candidate
    codex_runtime["scenario"].write_text('{"login_exit":1}')
    before = codex_runtime["log"].read_bytes()
    assert cli("--plan", "--evidence", inventory) == 0
    report = capsys.readouterr().out
    assert "dirty" in report and digest in report
    assert f"REUSE {OLD}" in report and f"FRESH {NEW}" in report
    assert "unknown" in report and "1 reused" in report and "1 fresh" in report
    assert not RESULTS.exists()
    assert codex_runtime["log"].read_bytes() == before


@pytest.fixture
def clean(candidate, monkeypatch, codex_runtime):
    git = sweep._git
    monkeypatch.setattr(sweep, "_git", lambda *args: "" if args[0] == "status" else git(*args))
    codex_runtime["scenario"].write_text(json.dumps({"reply": "NO", "schema_reply": '{"answers":[true,false]}'}))
    return candidate


def test_release_refuses_partial_unapproved_or_unpriced_work_before_dispatch(clean, codex_runtime, capsys):
    cli, inventory, digest = clean
    before = codex_runtime["log"].read_bytes()
    for args, reason in [
        (["--cases", OLD], "full suite"),
        (["--runs", "1"], "full suite"),
        (["--evidence", inventory], "inventory digest"),
        (["--evidence", inventory, "--approve-evidence", "a" * 64], "inventory digest"),
        (["--evidence", inventory, "--approve-evidence", digest], "unknown"),
        ([], "unknown"),
    ]:
        assert cli("--release-verdict", "v1", *args) == 3
        assert reason in capsys.readouterr().out
    assert codex_runtime["log"].read_bytes() == before
    assert not RESULTS.exists()


def test_mixed_and_fresh_releases_agree_and_document_every_case(clean, codex_runtime):
    cli, inventory, digest = clean
    args = ["--override-budget", "--release-verdict"]
    assert cli(*args, "v1", "--evidence", inventory, "--approve-evidence", digest) == 0
    mixed = json.loads((RESULTS / "verdict-v1.json").read_text())
    report = (RESULTS / "verdict-v1.md").read_text()
    source = mixed["cases"][OLD]["source"]
    assert source["sha256"] == inventory.read_text().split()[0]
    assert digest in report and source["sha256"] in report and "override" in report
    assert "1 reused" in report and "1 fresh" in report and "no reviewed evidence" in report
    assert not list(RESULTS.glob(f"sweep-*/case-{OLD}-*"))
    assert len(list(RESULTS.glob(f"sweep-*/case-{NEW}-*"))) == 5
    assert cli(*args, "v2") == 0
    fresh = json.loads((RESULTS / "verdict-v2.json").read_text())
    assert fresh["overall"] == mixed["overall"] == "PASS"
    assert fresh["totals"] == mixed["totals"] == {"PASS": 2, "FAIL": 0, "UNMEASURED": 0}
    for name in (OLD, NEW):
        assert fresh["cases"][name]["aggregate"] == mixed["cases"][name]["aggregate"]
    assert (RESULTS / "HISTORY.md").read_text().count("[release:") == 2


def test_paused_release_can_only_resume_missing_slots_with_the_same_pinned_evidence(
        clean, monkeypatch, codex_runtime):
    cli, inventory, digest = clean
    args = ["--release-verdict", "v3", "--evidence", inventory, "--approve-evidence", digest,
            "--override-budget"]
    from types import SimpleNamespace

    def clock():
        return 7200 if list(RESULTS.glob(f"sweep-*/case-{NEW}-slot0.json")) else 0

    monkeypatch.setattr(sweep, "time", SimpleNamespace(monotonic=clock))
    assert cli(*args) == 2
    path, = RESULTS.glob("sweep-*/ledger.json")
    assert not list(RESULTS.rglob("verdict*")) and not (RESULTS / "HISTORY.md").exists()
    ledger = sweep.load_ledger(path)
    assert ledger["cases"][NEW]["status"] == "pending"
    assert ledger["cases"][NEW]["slots"][0]["status"] == "done"
    before = codex_runtime["log"].read_bytes()
    resume = ["--resume", path]
    assert cli(*resume) == 3
    assert cli(*resume, "--release-verdict", "v3", "--override-budget") == 3
    assert cli("--plan", "--evidence", inventory, *resume) == 0
    assert ledger == sweep.load_ledger(path)
    for damage in ("aggregate", "missing", "short", "threshold"):
        broken = sweep.load_ledger(path)
        if damage == "aggregate":
            broken["cases"][OLD]["aggregate"]["rate"] = 0
        if damage == "missing":
            del broken["cases"][OLD]
        if damage == "short":
            broken["cases"][NEW]["slots"].pop()
        if damage == "threshold":
            broken["thresholds"]["layer0"]["trigger_accuracy"] = 0
        sweep.save_ledger(broken, path)
        assert cli(*args, *resume) == 3
        sweep.save_ledger(ledger, path)
    assert codex_runtime["log"].read_bytes() == before
    # A copied same-case output cannot substitute for a pending measurement.
    original = path.parent / f"case-{NEW}-slot0.json"
    (path.parent / f"case-{NEW}-slot1.json").write_bytes(original.read_bytes())
    assert cli(*args, *resume) == 0
    log = codex_runtime["log"].read_bytes()[len(before):]
    assert log.count(b'"method": "turn/start"') == 6  # 2 canaries + 4 remaining slots


@pytest.mark.parametrize("candidate", ["trigger_sc_explicit_1"], indirect=True)
def test_verified_failure_stops_before_canaries_and_does_not_publish(clean, codex_runtime):
    cli, inventory, digest = clean
    before = codex_runtime["log"].read_bytes()
    assert cli("--release-verdict", "v4", "--evidence", inventory, "--approve-evidence", digest) == 1
    assert codex_runtime["log"].read_bytes() == before
    local, = RESULTS.glob("sweep-*/verdict.json")
    verdict = json.loads(local.read_text())
    assert verdict["overall"] == "FAIL" and verdict["certification"]["blocked"] == 1
    assert not (RESULTS / "HISTORY.md").exists()
    assert not list(RESULTS.glob("verdict-*"))


def test_resume_rejects_aggregate_only_pass_and_preserves_fresh_failure(clean, codex_runtime):
    cli, _, _ = clean
    args = ["--release-verdict", "v5", "--override-budget", "--workers", "1"]
    codex_runtime["scenario"].write_text(json.dumps({"reply": "YES", "schema_reply": '{"answers":[true,false]}'}))
    assert cli(*args) == 1
    path, = RESULTS.glob("sweep-*/ledger.json")
    resume = [*args, "--resume", path]
    original = path.read_bytes()
    before = codex_runtime["log"].read_bytes()
    broken = sweep.load_ledger(path)
    first = broken["cases"][OLD]
    first.update(verdict="PASS", aggregate={"rate": 1})
    first["slots"][2] = {"status": "pending", "result": None}
    sweep.save_ledger(broken, path)
    assert cli(*resume) == 3
    path.write_bytes(original)
    # Simulate a crash after checkpointing the fifth answer, before the case verdict.
    interrupted = sweep.load_ledger(path)
    interrupted["cases"][OLD].update(status="running", aggregate=None, verdict=None,
                                     runs_valid=None, runs_total=None)
    sweep.save_ledger(interrupted, path)
    assert cli(*resume) == 1
    assert sweep.load_ledger(path)["cases"][OLD]["verdict"] == "FAIL"
    assert before == codex_runtime["log"].read_bytes()
    assert not (RESULTS / "HISTORY.md").exists()


def test_certification_requires_repository_root_and_nonempty_suite(clean, monkeypatch):
    cli, _, _ = clean
    config = Path(sweep.RELEASE_CONFIG).resolve()
    for args in (["--plan"], ["--release-verdict", "empty", "--override-budget"]):
        with monkeypatch.context() as other:
            other.chdir("evals")
            assert cli(*args, "--config", config) == 3
        with monkeypatch.context() as empty:
            empty.setattr(sweep.runner, "collect_cases", lambda **kwargs: [])
            assert cli(*args) == 3
    assert not RESULTS.exists()


def test_recovered_slot_needs_an_independent_turn_from_the_same_sweep(clean, codex_runtime):
    cli, inventory, digest = clean
    args = ["--release-verdict", "v6", "--evidence", inventory, "--approve-evidence", digest,
            "--override-budget"]
    assert cli(*args) == 0
    path, = RESULTS.glob("sweep-*/ledger.json")
    output = path.parent / f"case-{NEW}-slot1.json"
    before = codex_runtime["log"].read_bytes()
    for damage in ("duplicate", "usage", "different sweep"):
        ledger = sweep.load_ledger(path)
        case = ledger["cases"][NEW]
        data = json.loads(output.read_text())
        record = case["slots"][1]["result"]
        if damage == "duplicate":
            record = case["slots"][0]["result"]
        elif damage == "usage":
            del record["codex_calls"][0]["usage"]
        else:
            data["release_slot"] = ["another-sweep", output.name]
        data["cases"][0]["run_records"] = [record]
        case["slots"][1]["result"] = record
        output.write_text(json.dumps(data))
        original = path.read_bytes()
        sweep.save_ledger(ledger, path)
        assert cli(*args, "--resume", path) == 3, damage
        path.write_bytes(original)
    assert codex_runtime["log"].read_bytes() == before
