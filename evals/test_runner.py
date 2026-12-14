"""Fast, dependency-free unit tests for the eval runner.
Run: python3 evals/test_runner.py   (from repo root)

Everything here is offline — no `claude -p`, no network.
"""
import csv
import os
import re
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from statistics import fmean
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner  # noqa: E402
from runner import (  # noqa: E402
    DEFAULT_THRESHOLDS, aggregate, case_gate, collect_cases, report_path)


import json  # noqa: E402

# A skill call is one `claude -p` invocation; these fakes stand in for it.
_SKILL_CFG = {"skill": {"max_attempts": 3, "retry_backoff": 0},
              "judge": {"max_attempts": 1, "retry_backoff": 0}}
_L3_CASE = {"layer": 3, "skill": "causal-did", "name": "t",
            "user_message": "hi", "expected": {}}


class _P:
    def __init__(self, stdout="", returncode=0, stderr=""):
        self.stdout, self.returncode, self.stderr = stdout, returncode, stderr


def _ok(text="```python\nprint(1)\n```"):
    return _P(json.dumps({"result": text, "usage": {"input_tokens": 1, "output_tokens": 2}}))


def _with_fake_cli(replies, fn):
    """Replace runner.run_subprocess_grouped, serving (or raising) each reply in turn."""
    calls = {"n": 0}
    real = runner.run_subprocess_grouped

    def fake(*a, **k):
        i = min(calls["n"], len(replies) - 1)
        calls["n"] += 1
        reply = replies[i]
        if isinstance(reply, BaseException):
            raise reply
        return reply

    runner.run_subprocess_grouped = fake
    try:
        return fn(), calls
    finally:
        runner.run_subprocess_grouped = real


def test_skill_call_retries_transient_failure():
    # One rate-limited blip must not cost the run — retry, then score normally.
    out, calls = _with_fake_cli(
        [_P("", returncode=1, stderr=""), _ok()],
        lambda: runner.run_case_cli(dict(_L3_CASE), _SKILL_CFG, 1))
    assert calls["n"] == 2, calls
    assert len(out) == 1 and not out[0].get("invalid"), out


def test_skill_call_gives_up_after_max_attempts():
    out, calls = _with_fake_cli(
        [_P("", returncode=1, stderr="")],
        lambda: runner.run_case_cli(dict(_L3_CASE), _SKILL_CFG, 1))
    assert calls["n"] == 3, calls
    assert out[0]["invalid"] == "skill_error", out
    assert out[0]["error"], out


def test_skill_empty_response_retries_then_marks_invalid():
    out, calls = _with_fake_cli(
        [_P(json.dumps({"result": "  ", "usage": {}}))],
        lambda: runner.run_case_cli(dict(_L3_CASE), _SKILL_CFG, 1))
    assert calls["n"] == 3, calls
    assert out[0]["invalid"] == "empty_response", out


def test_skill_retry_actually_sleeps_between_attempts():
    # Guards the backoff path itself: with a non-zero backoff the retry must call
    # time.sleep, not blow up on a missing import the zero-backoff tests never hit.
    slept = []
    real_sleep = runner.time.sleep
    runner.time.sleep = lambda s: slept.append(s)
    try:
        cfg = {"skill": {"max_attempts": 3, "retry_backoff": 2}}
        _with_fake_cli([_P("", returncode=1)],
                       lambda: runner.run_case_cli(dict(_L3_CASE), cfg, 1))
    finally:
        runner.time.sleep = real_sleep
    assert slept == [2, 4], slept  # exponential, and no sleep after the last try


def test_skill_unparseable_stdout_retries_then_marks_invalid():
    out, calls = _with_fake_cli(
        [_P("not json")],
        lambda: runner.run_case_cli(dict(_L3_CASE), _SKILL_CFG, 1))
    assert calls["n"] == 3, calls
    assert out[0]["invalid"] == "skill_error", out


def test_skill_timeout_is_config_driven():
    # The old hard-coded 450s default made the release timeout un-pinnable —
    # config.skill.timeout must reach run_subprocess_grouped's timeout kwarg.
    captured = {}
    real = runner.run_subprocess_grouped

    def fake(*a, **k):
        captured["timeout"] = k.get("timeout")
        return _ok()

    runner.run_subprocess_grouped = fake
    try:
        cfg = {"skill": {"max_attempts": 3, "retry_backoff": 0, "timeout": 999},
               "judge": {"max_attempts": 1, "retry_backoff": 0}}
        runner.run_case_cli(dict(_L3_CASE), cfg, 1)
    finally:
        runner.run_subprocess_grouped = real
    assert captured["timeout"] == 999, captured


def test_skill_timeout_is_terminal_not_retried():
    # Retrying a genuine timeout burns 3x the wait for the same outcome — the
    # failure mode that stalled the auditor cases. One attempt, then give up.
    out, calls = _with_fake_cli(
        [runner.subprocess.TimeoutExpired(cmd="claude", timeout=1), _ok()],
        lambda: runner.run_case_cli(dict(_L3_CASE), _SKILL_CFG, 1))
    assert calls["n"] == 1, calls
    assert out[0]["invalid"] == "skill_timeout", out


def _run_workflow(case, replies, judge_error=None):
    calls = []
    responses = iter(replies)

    def fake_skill(args, *, timeout, cwd):
        calls.append((args, Path(args[4]).read_text(), timeout, cwd))
        reply = next(responses)
        if isinstance(reply, Exception):
            raise reply
        return _ok(reply)

    with patch.object(runner, "run_subprocess_grouped", fake_skill), \
            patch("scorer._call_judge", return_value=[True] * len(case["rubric"]),
                  side_effect=judge_error) as judge:
        [run] = runner.run_case_l5_cli(case, _SKILL_CFG, 1)
    return run, calls, judge


def test_two_step_workflows_keep_their_prompts_and_result_shape():
    cases = [runner.load_case(str(path)) for path in Path("evals/cases/layer5").glob("*.yaml")]
    two_steps = [case for case in cases if len(case["steps"]) == 2]
    assert two_steps
    for case in two_steps:
        run, calls, judge = _run_workflow(case, ["analysis", "handoff"])
        assert len(calls) == 2, case["name"]
        prompts = [case["steps"][0]["scenario"], calls[1][0][2]]
        assert case["steps"][0]["scenario"] in prompts[1]
        assert "analysis" in prompts[1]
        assert prompts[1].endswith(case["steps"][1]["scenario"].strip())
        for step, (args, system_prompt, _, cwd), message in zip(case["steps"], calls, prompts):
            assert cwd is None
            assert args[:4] == ["claude", "-p", message, "--system-prompt-file"]
            assert args[5:] == [
                "--model", "sonnet", "--output-format", "json", "--tools", "Read,Glob,Grep",
                "--dangerously-skip-permissions", "--no-session-persistence", "--setting-sources", "local",
            ]
            skill = runner.load_skill(step["skill"])
            refs = runner.load_references(step.get("references", case.get("references", [])))
            assert system_prompt == (f"{skill}\n\n{refs}" if refs else skill)
            assert not Path(args[4]).exists()
        judge.assert_called_once()
        assert "Read both responses carefully" in judge.call_args.args[0]
        assert "<step1_response>\nanalysis\n</step1_response>" in judge.call_args.args[0]
        assert "<step2_response>\nhandoff\n</step2_response>" in judge.call_args.args[0]
        assert run == {
            "run": 1, "step1_response": "analysis", "step2_response": "handoff",
            "response": "--- Step 1 ---\nanalysis\n\n--- Step 2 ---\nhandoff",
            "tokens": {"input": 2, "output": 4},
            "scores": {"handoff_quality": 1.0, "questions_passed": len(case["rubric"]),
                       "questions_total": len(case["rubric"]),
                       "question_answers": [True] * len(case["rubric"]),
                       "questions_asked": [q["question"] if isinstance(q, dict) else q for q in case["rubric"]],
                       "question_ids": (["verified_profit_handoff", None, None, None, None]
                                        if case["name"] == "workflow_did_to_roi" else [None] * len(case["rubric"]))},
        }


def test_three_step_report_workflow_runs_and_grades_the_full_chain():
    case = runner.load_case("evals/cases/layer5/workflow_auditor_to_report.yaml")
    with Path("evals/data/did_clean.csv").open() as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == 2400
    assert len({row["store"] for row in rows}) == 100
    assert len({row["store"] for row in rows if row["treated"] == "1"}) == 50
    assert {int(row["month"]) for row in rows if row["post"] == "0"} == set(range(1, 12))
    assert {int(row["month"]) for row in rows if row["post"] == "1"} == set(range(12, 25))
    means = {
        (treated, post): fmean(float(row["sales"]) for row in rows
                              if row["treated"] == treated and row["post"] == post)
        for treated in ("0", "1") for post in ("0", "1")
    }
    contrast = (means["1", "1"] - means["1", "0"]) - (means["0", "1"] - means["0", "0"])
    assert abs(contrast - 5.021436363636369) < 1e-10
    analysis = "Synthetic supplied DiD: 5.02 sales units per treated store-month. No files saved."
    audit = "Audit: parallel trends unverified; confidence interval unavailable. No files saved."
    report = "Hybrid report: synthetic 5.02 sales units; Limitations: parallel trends unverified."
    run, calls, judge = _run_workflow(case, [analysis, audit, report])

    assert len(calls) == 3
    first, second, third = calls
    first_prompt = first[0][2]
    assert f"{contrast:.2f} sales units per treated store-month" in first_prompt
    for context in ("synthetic", "100 stores", "24 months", "50", "month 12", "1-11", "12-24",
                    "never-treated", "evals/data/did_clean.csv", "supplied point estimate"):
        assert context in first_prompt
    for call in calls:
        assert call[0][call[0].index("--tools") + 1] == "Read,Glob,Grep"
        assert "response-based" in call[0][2]
        assert "no execution or file-writing tools" in call[0][2]
        assert "Do not claim" in call[0][2]
    assert first[3] and first[3] == second[3] == third[3]
    assert Path(first[3]) != Path.cwd()
    assert not Path(first[3]).exists()
    assert all(not Path(call[0][4]).exists() for call in calls)
    assert analysis in second[0][2]
    report_prompt = third[0][2]
    assert "causal-did" in report_prompt and analysis in report_prompt
    assert "causal-auditor" in report_prompt and audit in report_prompt
    assert case["steps"][2]["scenario"].strip() in report_prompt

    judge.assert_called_once()
    judge_prompt, questions, *_ = judge.call_args.args
    assert f"<step1_response>\n{analysis}\n</step1_response>" in judge_prompt
    assert f"<step2_response>\n{audit}\n</step2_response>" in judge_prompt
    assert f"<step3_response>\n{report}\n</step3_response>" in judge_prompt
    assert questions == len(case["rubric"])
    assert all((question["question"] if isinstance(question, dict) else question) in judge_prompt
               for question in case["rubric"])
    assert run["step3_response"] == report
    assert run["tokens"] == {"input": 3, "output": 6}
    assert run["scores"]["handoff_quality"] == 1.0


def test_three_step_report_workflow_keeps_outputs_on_failure():
    case = runner.load_case("evals/cases/layer5/workflow_auditor_to_report.yaml")
    for reply, judge_error, expected_reason, final_output, tokens in (
        (runner.subprocess.TimeoutExpired("claude", 450), None, "skill_timeout", "",
         {"input": 2, "output": 4}),
        ("Hybrid report", runner.JudgeError("no reply"), "judge_error", "Hybrid report",
         {"input": 3, "output": 6}),
    ):
        run, calls, judge = _run_workflow(case, ["DID estimate is 12", "Audit flags selection", reply], judge_error)
        assert len(calls) == 3
        assert run["invalid"] == expected_reason
        assert run["scores"] == {}
        assert run["step1_response"] == "DID estimate is 12"
        assert run["step2_response"] == "Audit flags selection"
        assert run["step3_response"] == final_output
        assert run["tokens"] == tokens
        assert judge.call_count == int(judge_error is not None)
        assert not Path(calls[0][3]).exists()
        assert all(not Path(call[0][4]).exists() for call in calls)


def test_three_step_report_workflow_rejects_invalid_step_before_any_call():
    for field, value, expected in (
        ("input_from", "step_3", "step 3 input_from"),
        ("skill", "causal-report-typo", "step 3 skill not found"),
        ("references", 1, "step 3 references must be a list"),
        ("references", [1], "step 3 references entries must be non-empty strings"),
        ("references", ["references/missing-test-reference.md"], "step 3 reference not found"),
    ):
        case = runner.load_case("evals/cases/layer5/workflow_auditor_to_report.yaml")
        case["steps"][2][field] = value
        run, calls, judge = _run_workflow(case, ["analysis", "audit", "report"])
        assert not calls, (field, value, len(calls))
        judge.assert_not_called()
        assert run["invalid"] == "run_error"
        assert expected in run["error"]


# --- D5: artifact fixture provisioning ---

def test_link_plugin_dirs_makes_templates_and_references_readable():
    # Regression test for a real bug this session: sandboxing run_case_cli's cwd broke
    # every method skill's "Read the appropriate template from templates/r/X.md" —
    # confirmed by a direct probe (empty cwd -> Read returns "does not exist"), and the
    # model then silently improvised code instead of copying the template, with no
    # visible error. templates/ and references/ must resolve from the sandbox exactly
    # as they do from the real repo root.
    with tempfile.TemporaryDirectory() as workdir:
        runner._link_plugin_dirs(workdir)
        linked_template = Path(workdir) / "templates" / "python" / "dag.md"
        linked_reference = Path(workdir) / "references" / "lessons.md"
        assert linked_template.read_text() == Path("templates/python/dag.md").read_text()
        assert linked_reference.read_text() == Path("references/lessons.md").read_text()


def test_link_plugin_dirs_does_not_expose_evals_or_docs():
    with tempfile.TemporaryDirectory() as workdir:
        runner._link_plugin_dirs(workdir)
        assert not (Path(workdir) / "evals").exists()
        assert not (Path(workdir) / "docs").exists()


_IV_ASSETS = ("templates/r/iv.md", "templates/python/iv.md", "references/preflight.md")
_READ_IV_ASSETS = """
import hashlib
import json
import sys
from pathlib import Path

assert not Path("evals").exists()
assert not Path("docs").exists()
digests = {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in sys.argv[1:]}
print(json.dumps({"result": json.dumps(digests), "usage": {"input_tokens": 1, "output_tokens": 2}}))
"""


def test_run_case_cli_child_reads_the_iv_assets_from_its_workspace():
    expected = {name: sha256(Path(name).read_bytes()).hexdigest() for name in _IV_ASSETS}
    execute = runner.run_subprocess_grouped
    workdirs = []

    def fake_cli(args, *, timeout, cwd):
        assert args[:4] == ["claude", "-p", "hi", "--system-prompt-file"]
        assert args[5:] == [
            "--model", "sonnet", "--output-format", "json", "--tools", "Read,Glob,Grep",
            "--dangerously-skip-permissions", "--no-session-persistence", "--setting-sources", "local",
        ]
        workdirs.append(Path(cwd))
        return execute([sys.executable, "-c", _READ_IV_ASSETS, *_IV_ASSETS], timeout=timeout, cwd=cwd)

    with patch.object(runner, "run_subprocess_grouped", fake_cli):
        [result] = runner.run_case_cli(dict(_L3_CASE, skill="causal-iv"), _SKILL_CFG, 1)

    assert "invalid" not in result, result
    assert json.loads(result["response"]) == expected
    assert result["tokens"] == {"input": 1, "output": 2}
    [workdir] = workdirs
    assert not workdir.exists()


def test_case_workspace_stages_frozen_assets_and_cleans_up_on_failure():
    expected = {name: f"frozen: {name}\n".encode() for name in _IV_ASSETS}
    failure = RuntimeError("probe failed")
    with tempfile.TemporaryDirectory() as root:
        asset_root = Path(root)
        for name, content in expected.items():
            asset = asset_root / name
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_bytes(content)

        try:
            with runner.case_workspace({}, asset_root=asset_root) as workspace:
                workdir = Path(workspace)
                for name, content in expected.items():
                    assert (workdir / name).read_bytes() == content
                raise failure
        except RuntimeError as error:
            assert error is failure
        else:
            raise AssertionError("the workspace suppressed the probe failure")

        assert not workdir.exists()
        assert all((asset_root / name).read_bytes() == content for name, content in expected.items())


def test_provision_artifact_fixture_copies_tree_into_sandbox():
    # source must resolve under evals/fixtures/ (confinement, see below) -- a real
    # fixture lives there, so the probe dir does too rather than at system temp.
    with tempfile.TemporaryDirectory(dir="evals/fixtures") as fixture_dir, \
            tempfile.TemporaryDirectory() as workdir:
        (Path(fixture_dir) / "plan.md").write_text("plan contents")
        case = {"input_mode": "artifact",
                "artifact_fixture": {"source": fixture_dir, "dest": "docs/causal-plans/probe"}}
        runner._provision_artifact_fixture(case, workdir)
        copied = Path(workdir) / "docs/causal-plans/probe/plan.md"
        assert copied.read_text() == "plan contents"


def test_provision_artifact_fixture_noop_without_artifact_input_mode():
    with tempfile.TemporaryDirectory() as fixture_dir, tempfile.TemporaryDirectory() as workdir:
        (Path(fixture_dir) / "plan.md").write_text("plan contents")
        case = {"input_mode": "inline",
                "artifact_fixture": {"source": fixture_dir, "dest": "docs/causal-plans/probe"}}
        runner._provision_artifact_fixture(case, workdir)
        assert not (Path(workdir) / "docs").exists()


# --- Fixture confinement (P1: Path(workdir) / abs_path silently discards workdir) ---

def test_provision_artifact_fixture_rejects_absolute_dest():
    with tempfile.TemporaryDirectory(dir="evals/fixtures") as fixture_dir, \
            tempfile.TemporaryDirectory() as workdir, \
            tempfile.TemporaryDirectory() as outside:
        (Path(fixture_dir) / "plan.md").write_text("plan contents")
        escape_target = str(Path(outside) / "probe")
        case = {"input_mode": "artifact",
                "artifact_fixture": {"source": fixture_dir, "dest": escape_target}}
        try:
            runner._provision_artifact_fixture(case, workdir)
        except ValueError as e:
            assert "dest" in str(e), e
        else:
            raise AssertionError("expected ValueError for absolute dest")
        assert not (Path(outside) / "probe").exists()


def test_provision_artifact_fixture_rejects_dotdot_traversal():
    with tempfile.TemporaryDirectory(dir="evals/fixtures") as fixture_dir, \
            tempfile.TemporaryDirectory() as workdir:
        (Path(fixture_dir) / "plan.md").write_text("plan contents")
        case = {"input_mode": "artifact",
                "artifact_fixture": {"source": fixture_dir, "dest": "../../escape"}}
        try:
            runner._provision_artifact_fixture(case, workdir)
        except ValueError as e:
            assert "dest" in str(e), e
        else:
            raise AssertionError("expected ValueError for '..' traversal in dest")
        assert not (Path(workdir).parent.parent / "escape").exists()


def test_provision_artifact_fixture_rejects_symlink_escape():
    # A relative-looking dest can still resolve outside workdir if a path component
    # inside the sandbox is a symlink to somewhere else -- the string-level '..'/absolute
    # checks can't see this; only resolving the final path and checking containment can.
    with tempfile.TemporaryDirectory(dir="evals/fixtures") as fixture_dir, \
            tempfile.TemporaryDirectory() as workdir, \
            tempfile.TemporaryDirectory() as outside:
        (Path(fixture_dir) / "plan.md").write_text("plan contents")
        os.symlink(outside, Path(workdir) / "link")
        case = {"input_mode": "artifact",
                "artifact_fixture": {"source": fixture_dir, "dest": "link/probe"}}
        try:
            runner._provision_artifact_fixture(case, workdir)
        except ValueError as e:
            assert "escapes" in str(e), e
        else:
            raise AssertionError("expected ValueError for symlink escaping the sandbox")
        assert not (Path(outside) / "probe").exists()


# --- Fixture confinement: source side (D5 fixed dest confinement, missed source) ---

def test_provision_artifact_fixture_rejects_source_outside_fixtures_root():
    # The concrete threat: a source that IS a real, existing, readable directory --
    # just not one under evals/fixtures/. shutil.copytree would happily copy it
    # wholesale into the model-readable sandbox with no confinement check at all.
    # An absolute path to a real directory outside evals/fixtures/ is exactly this case.
    with tempfile.TemporaryDirectory() as outside, tempfile.TemporaryDirectory() as workdir:
        (Path(outside) / "plan.md").write_text("plan contents")
        case = {"input_mode": "artifact",
                "artifact_fixture": {"source": outside, "dest": "docs/causal-plans/probe"}}
        try:
            runner._provision_artifact_fixture(case, workdir)
        except ValueError as e:
            assert "escapes evals/fixtures/" in str(e), e
        else:
            raise AssertionError("expected ValueError for source outside evals/fixtures/")
        assert not (Path(workdir) / "docs").exists()


def test_provision_artifact_fixture_accepts_absolute_source_when_contained():
    # Unlike dest (where an absolute value defeats the Path(workdir)/dest join), an
    # absolute source is fine as long as it resolves inside evals/fixtures/ -- there is
    # no equivalent join for source to defeat, so containment alone must decide this.
    # tempfile.TemporaryDirectory(dir=...) always returns absolute paths, exercising
    # exactly this.
    with tempfile.TemporaryDirectory(dir="evals/fixtures") as fixture_dir, \
            tempfile.TemporaryDirectory() as workdir:
        assert Path(fixture_dir).is_absolute(), fixture_dir
        (Path(fixture_dir) / "plan.md").write_text("plan contents")
        case = {"input_mode": "artifact",
                "artifact_fixture": {"source": fixture_dir, "dest": "docs/causal-plans/probe"}}
        runner._provision_artifact_fixture(case, workdir)
        copied = Path(workdir) / "docs/causal-plans/probe/plan.md"
        assert copied.read_text() == "plan contents"


def test_provision_artifact_fixture_rejects_dotdot_source():
    with tempfile.TemporaryDirectory() as workdir:
        case = {"input_mode": "artifact",
                "artifact_fixture": {"source": "../../etc", "dest": "docs/causal-plans/probe"}}
        try:
            runner._provision_artifact_fixture(case, workdir)
        except ValueError as e:
            assert "source" in str(e), e
        else:
            raise AssertionError("expected ValueError for '..' traversal in source")
        assert not (Path(workdir) / "docs").exists()


def test_provision_artifact_fixture_rejects_source_escaping_via_symlink():
    # A relative-looking source can still resolve outside evals/fixtures/ if a path
    # component is a symlink to somewhere else -- the string-level '..' check alone
    # can't see this; only resolving the final path and checking containment can.
    with tempfile.TemporaryDirectory() as outside, tempfile.TemporaryDirectory() as workdir:
        link = Path("evals/fixtures/_test_probe_link")
        try:
            os.symlink(outside, link)
            case = {"input_mode": "artifact",
                    "artifact_fixture": {"source": "evals/fixtures/_test_probe_link",
                                          "dest": "docs/causal-plans/probe"}}
            try:
                runner._provision_artifact_fixture(case, workdir)
            except ValueError as e:
                assert "escapes" in str(e), e
            else:
                raise AssertionError("expected ValueError for source escaping evals/fixtures/ via symlink")
            assert not (Path(workdir) / "docs").exists()
        finally:
            link.unlink(missing_ok=True)


def test_provision_artifact_fixture_rejects_symlinked_file_inside_confined_source():
    # The confinement check in the prior two tests validates the SOURCE ROOT's own
    # resolved path -- it never inspects what's inside a legitimately-confined directory.
    # shutil.copytree's default symlinks=False DEREFERENCES symlinks during copy, so a
    # symlink sitting inside an otherwise-confined fixture, pointing anywhere else on
    # disk, gets its target's actual content copied in as a plain file. Reproduces the
    # exact bug (verified manually with a symlink to /etc/hosts; using a synthetic
    # "secret" file here so the test doesn't depend on /etc/hosts being readable).
    with tempfile.TemporaryDirectory(dir="evals/fixtures") as fixture_dir, \
            tempfile.TemporaryDirectory() as outside, \
            tempfile.TemporaryDirectory() as workdir:
        (Path(fixture_dir) / "plan.md").write_text("legit content")
        secret = Path(outside) / "secret.txt"
        secret.write_text("should never leak into the sandbox")
        os.symlink(secret, Path(fixture_dir) / "evil_link")
        case = {"input_mode": "artifact",
                "artifact_fixture": {"source": fixture_dir, "dest": "docs/causal-plans/probe"}}
        try:
            runner._provision_artifact_fixture(case, workdir)
        except ValueError as e:
            assert "symlink" in str(e), e
        else:
            raise AssertionError("expected ValueError for a symlink inside the fixture source")
        assert not (Path(workdir) / "docs").exists(), "nothing should have been copied at all"


def test_provision_artifact_fixture_rejects_symlinked_dir_inside_confined_source():
    with tempfile.TemporaryDirectory(dir="evals/fixtures") as fixture_dir, \
            tempfile.TemporaryDirectory() as outside, \
            tempfile.TemporaryDirectory() as workdir:
        (Path(fixture_dir) / "plan.md").write_text("legit content")
        (Path(outside) / "secret.txt").write_text("should never leak into the sandbox")
        os.symlink(outside, Path(fixture_dir) / "evil_dir")
        case = {"input_mode": "artifact",
                "artifact_fixture": {"source": fixture_dir, "dest": "docs/causal-plans/probe"}}
        try:
            runner._provision_artifact_fixture(case, workdir)
        except ValueError as e:
            assert "symlink" in str(e), e
        else:
            raise AssertionError("expected ValueError for a symlinked directory inside the fixture source")
        assert not (Path(workdir) / "docs").exists(), "nothing should have been copied at all"


def test_run_case_cli_provisions_fixture_before_invoking_the_skill():
    # The fixture must already be on disk, at the declared dest, inside the sandbox
    # cwd handed to the skill invocation -- not before the workdir exists, not after.
    seen = {}

    def fake(*a, **k):
        cwd = k.get("cwd")
        seen["cwd_passed"] = cwd is not None
        seen["fixture_present"] = cwd is not None and (
            Path(cwd) / "docs/causal-plans/probe/plan.md").exists()
        return _ok()

    real = runner.run_subprocess_grouped
    runner.run_subprocess_grouped = fake
    try:
        with tempfile.TemporaryDirectory(dir="evals/fixtures") as fixture_dir:
            (Path(fixture_dir) / "plan.md").write_text("plan contents")
            case = dict(_L3_CASE, input_mode="artifact",
                        artifact_fixture={"source": fixture_dir,
                                           "dest": "docs/causal-plans/probe"})
            runner.run_case_cli(case, _SKILL_CFG, 1)
    finally:
        runner.run_subprocess_grouped = real
    assert seen["cwd_passed"], seen
    assert seen["fixture_present"], seen


def test_judge_error_reason_propagates_not_flattened():
    # runner.py previously hardcoded "judge_error" for every JudgeError, which
    # would have hidden the new judge_timeout/malformed_response distinctions.
    real_score = runner.score_response

    def fake_score(*a, **k):
        raise runner.JudgeError("boom", reason="judge_timeout")

    runner.score_response = fake_score
    try:
        out, _ = _with_fake_cli(
            [_ok()], lambda: runner.run_case_cli(dict(_L3_CASE), _SKILL_CFG, 1))
    finally:
        runner.score_response = real_score
    assert out[0]["invalid"] == "judge_timeout", out


def _runs(layer, scores_list, invalid_after=0):
    """Build run records: one per scores dict, plus `invalid_after` invalid runs."""
    out = [{"run": i + 1, "scores": s, "tokens": {"input": 0, "output": 0}}
           for i, s in enumerate(scores_list)]
    for j in range(invalid_after):
        out.append(runner._invalid_run(len(out), "judge_error", "judge down"))
    return out


# --- Invalid runs must never be scored ---

def test_aggregate_excludes_invalid_runs():
    runs = _runs(1, [{"accuracy": 1.0}, {"accuracy": 1.0}, {"accuracy": 0.4}],
                 invalid_after=2)
    agg = aggregate(runs, {"layer": 1})
    assert agg["runs_valid"] == 3, agg
    assert agg["runs_total"] == 5, agg
    assert abs(agg["rate"] - (1.0 + 1.0 + 0.4) / 3) < 1e-9, agg


def test_aggregate_zero_valid_is_unmeasured():
    runs = _runs(1, [], invalid_after=5)
    agg = aggregate(runs, {"layer": 1})
    assert agg["rate"] is None, agg
    assert agg["runs_valid"] == 0 and agg["runs_total"] == 5, agg
    assert case_gate({"layer": 1}, agg) == "UNMEASURED", agg


def test_unmeasured_is_never_a_fail_on_any_layer():
    for layer in range(6):
        agg = aggregate(_runs(layer, [], invalid_after=3), {"layer": layer})
        assert case_gate({"layer": layer}, agg) == "UNMEASURED", (layer, agg)


def test_invalid_run_always_carries_a_nonempty_error():
    # Empty stderr used to produce an error-marked run with no error text.
    r = runner._invalid_run(0, "skill_error", "")
    assert r["invalid"] == "skill_error"
    assert r["error"], r


# --- Typed aggregates: no "3/5" or "n/a" strings in machine output ---

def test_aggregate_values_are_typed_not_strings():
    runs = _runs(3, [{"runs_without_error": True, "estimation_accurate": True,
                      "diagnostic_coverage": 1.0, "guard_passed": True}])
    agg = aggregate(runs, {"layer": 3})
    for key, val in agg.items():
        assert not isinstance(val, str), (key, val)


# --- L3 estimation: applicable-only denominator ---

def test_l3_est_na_when_no_ground_truth():
    # DAG structural cases have no true_effect -> estimation_accurate is None.
    runs = _runs(3, [{"runs_without_error": True, "estimation_accurate": None,
                      "diagnostic_coverage": 1.0, "guard_passed": True}] * 5)
    agg = aggregate(runs, {"layer": 3})
    assert agg["est_applicable"] == 0, agg
    assert case_gate({"layer": 3}, agg) == "PASS", agg  # must not fail an inapplicable gate


def test_l3_est_denominator_counts_applicable_only():
    scores = [
        {"runs_without_error": True, "estimation_accurate": True,
         "diagnostic_coverage": 1.0, "guard_passed": True},
        {"runs_without_error": True, "estimation_accurate": None,
         "diagnostic_coverage": 1.0, "guard_passed": True},
        {"runs_without_error": True, "estimation_accurate": False,
         "diagnostic_coverage": 1.0, "guard_passed": True},
    ]
    agg = aggregate(_runs(3, scores), {"layer": 3})
    assert agg["est_applicable"] == 2 and agg["est_ok"] == 1, agg
    assert case_gate({"layer": 3}, agg) == "FAIL", agg  # 1/2 = 0.5 < 0.8


def test_l3_missing_estimate_with_ground_truth_is_a_failure_not_a_skip():
    # A case declaring true_effect whose code never prints ESTIMATE: has failed the
    # estimation gate. Treating it as "inapplicable" would let it pass on runtime alone.
    from scorer import _score_layer3
    resp = "```python\nprint('no estimate here')\n```"
    out = _score_layer3(resp, {"true_effect": 4.0, "tolerance": 2.5, "code_runs": True},
                        {"layer": 3, "language": "python", "name": "t"})
    assert out["estimate"] is None, out
    assert out["estimation_accurate"] is False, out

    agg = aggregate(_runs(3, [{"runs_without_error": True, "estimation_accurate": False,
                               "diagnostic_coverage": 1.0, "guard_passed": True}] * 5),
                    {"layer": 3})
    assert agg["est_applicable"] == 5, agg
    assert case_gate({"layer": 3}, agg) == "FAIL", agg


def test_l3_gate_enforces_guards_but_not_diagnostic_coverage():
    base = {"runs_without_error": True, "estimation_accurate": True,
            "diagnostic_coverage": 1.0, "guard_passed": True}
    assert case_gate({"layer": 3}, aggregate(_runs(3, [base] * 5), {"layer": 3})) == "PASS"

    # diagnostic_coverage is REPORTED, NOT GATED. It is a literal substring match
    # (scorer.py:566) with demonstrated false negatives: did_basic_2x2 scored 0.33 while
    # clustering its SEs six times and reporting a 95% CI, having never written the exact
    # phrases. `must_include` alternates were built to cure that, but only 2 of 21 L3
    # cases use them and neither of the two cases that demonstrated the problem does. A
    # wording matcher must not be able to fail a release on its own.
    zero_diag = aggregate(_runs(3, [{**base, "diagnostic_coverage": 0.0}] * 5),
                          {"layer": 3})
    assert case_gate({"layer": 3}, zero_diag) == "PASS", zero_diag
    # …but it is still computed and reported, so the signal is not lost.
    assert zero_diag["diagnostic_coverage"] == 0.0, zero_diag

    bad_guard = aggregate(_runs(3, [{**base, "guard_passed": False}] * 5), {"layer": 3})
    assert case_gate({"layer": 3}, bad_guard) == "FAIL", bad_guard  # guard_pass_rate must be 1.0


def test_diagnostic_coverage_is_absent_from_every_gating_threshold_block():
    """An inert key inside a thresholds block reads as a gate on review. That is the
    dead-metadata problem section 3 removed from cases; it must not return via config."""
    import yaml
    assert "diagnostic_coverage" not in DEFAULT_THRESHOLDS["layer3"], DEFAULT_THRESHOLDS
    release = yaml.safe_load(
        (Path(__file__).resolve().parent / "config.release.yaml").read_text())
    assert "diagnostic_coverage" not in release["thresholds"]["layer3"], release
    # Still declared somewhere explicit, so dropping the gate is a decision, not a loss.
    assert "diagnostic_coverage" in release["reporting_only"]["layer3"], release


# --- Gate contract per layer (config.yaml is the source of truth) ---

def test_l0_gate():
    agg = aggregate(_runs(0, [{"correct": True}] * 5), {"layer": 0})
    assert case_gate({"layer": 0}, agg) == "PASS"
    agg = aggregate(_runs(0, [{"correct": True}] * 4 + [{"correct": False}]), {"layer": 0})
    assert case_gate({"layer": 0}, agg) == "FAIL"  # 0.8 < 0.9


def test_l1_gate_fails_on_forbidden_method_even_with_perfect_rubric():
    clean = aggregate(_runs(1, [{"accuracy": 1.0, "false_positives": []}] * 5), {"layer": 1})
    assert case_gate({"layer": 1}, clean) == "PASS", clean

    fp = aggregate(_runs(1, [{"accuracy": 1.0, "false_positives": ["RDD"]}] * 5), {"layer": 1})
    assert fp["false_positives"] == 5, fp
    assert case_gate({"layer": 1}, fp) == "FAIL", fp


def test_l2_gate_enforces_severity():
    good = aggregate(_runs(2, [{"violation_detected": True, "severity_correct": True}] * 5),
                     {"layer": 2})
    assert case_gate({"layer": 2}, good) == "PASS"
    # Detection perfect, severity 2/5 = 0.4 < 0.7 -> FAIL
    mixed = [{"violation_detected": True, "severity_correct": i < 2} for i in range(5)]
    agg = aggregate(_runs(2, mixed), {"layer": 2})
    assert case_gate({"layer": 2}, agg) == "FAIL", agg


def test_l2_multi_flag_case_requires_every_declared_flag_not_just_one():
    # D9: violation_detected = any(flag_answers) would pass a 2-flag case on a single
    # hit. flags_coverage (fraction of declared flags caught) must now gate detection
    # for cases declaring more than one flag -- a run that catches only 1 of 2 declared
    # flags must NOT count as detected, even though violation_detected is True.
    case = {"layer": 2, "expected": {"must_flag": ["relevance", "weak_instrument"]}}

    partial = [{"violation_detected": True, "flags_coverage": 0.5, "severity_correct": True}] * 5
    agg = aggregate(_runs(2, partial), case)
    assert agg["detected"] == 0, agg
    assert case_gate({"layer": 2}, agg) == "FAIL", agg

    full = [{"violation_detected": True, "flags_coverage": 1.0, "severity_correct": True}] * 5
    agg = aggregate(_runs(2, full), case)
    assert agg["detected"] == 5, agg
    assert case_gate({"layer": 2}, agg) == "PASS", agg

    # Single-flag cases are unaffected: violation_detected alone still gates.
    single_case = {"layer": 2, "expected": {"must_flag": ["parallel_trends"]}}
    single = [{"violation_detected": True, "flags_coverage": 1.0, "severity_correct": True}] * 5
    agg = aggregate(_runs(2, single), single_case)
    assert agg["detected"] == 5, agg
    assert case_gate({"layer": 2}, agg) == "PASS", agg


def test_l4_gate_requires_every_populated_dimension():
    dims = ["pedagogy", "safety", "actionable"]
    strong = {"pedagogy": 0.9, "safety": 0.9, "actionable": 0.9, "dimensions_present": dims}
    assert case_gate({"layer": 4}, aggregate(_runs(4, [strong] * 5), {"layer": 4})) == "PASS"

    # Average is 0.77 (passes an average>=0.7 rule) but pedagogy 0.4 must fail.
    lopsided = {"pedagogy": 0.4, "safety": 1.0, "actionable": 0.9,
                "dimensions_present": dims}
    agg = aggregate(_runs(4, [lopsided] * 5), {"layer": 4})
    assert agg["overall"] > 0.7, agg
    assert case_gate({"layer": 4}, agg) == "FAIL", agg


def test_l4_old_ledger_runs_fall_back_to_the_cases_declared_dimensions():
    # D9: runs recorded before `dimensions_present` existed carry no per-run marker.
    # Guessing "all three dimensions present" would force a dimension this case never
    # even declares a rubric for into a hard 0.0 average (scores.get(dim, 0.0)),
    # failing a case that never had a safety obligation to begin with. The compat rule
    # must fall back to the case's own on-file rubric dimensions instead.
    case_two_dims = {"layer": 4, "rubric": {"pedagogy": ["Q1?"], "actionable": ["Q2?"]}}
    legacy_runs = [{"pedagogy": 1.0, "actionable": 1.0}] * 5  # no dimensions_present key
    agg = aggregate(_runs(4, legacy_runs), case_two_dims)
    assert agg["pedagogy"] == 1.0 and agg["actionable"] == 1.0, agg
    assert agg["safety"] is None, agg  # excluded, not forced to 0.0
    assert agg["overall"] == 1.0, agg
    assert case_gate({"layer": 4}, agg) == "PASS", agg

    # A case with no rubric on file at all (or a bare legacy dict) still falls back to
    # the old "assume all three" guess -- there is nothing else to go on.
    agg_no_rubric = aggregate(_runs(4, legacy_runs), {"layer": 4})
    assert agg_no_rubric["safety"] == 0.0, agg_no_rubric


def test_l4_absent_dimension_is_skipped_not_zeroed():
    # A case that only populates pedagogy must not fail on empty safety/actionable.
    only_ped = {"pedagogy": 0.9, "safety": 0.0, "actionable": 0.0,
                "dimensions_present": ["pedagogy"]}
    agg = aggregate(_runs(4, [only_ped] * 5), {"layer": 4})
    assert agg["safety"] is None, agg
    assert case_gate({"layer": 4}, agg) == "PASS", agg


def test_l4_aggregate_absent_grading_contract_defaults_safely():
    # 0 of 180 real cases carry response_contract/deferred_rubric today —
    # this is what every one of them aggregates to, unchanged from pre-D1.
    strong = {"pedagogy": 0.9, "safety": 0.9, "actionable": 0.9,
              "dimensions_present": ["pedagogy", "safety", "actionable"]}
    agg = aggregate(_runs(4, [strong] * 5), {"layer": 4})
    assert agg["response_contract"] is None, agg
    assert agg["deferred_rubric"] == [], agg
    assert case_gate({"layer": 4}, agg) == "PASS", agg  # unaffected by the new keys


def test_l4_aggregate_propagates_deferred_rubric_and_response_contract():
    scored = {"pedagogy": 0.9, "safety": 0.9, "actionable": 0.9,
             "dimensions_present": ["pedagogy", "safety", "actionable"],
             "response_contract": "first_turn",
             "deferred_rubric": ["Was the adjustment set justified?"]}
    agg = aggregate(_runs(4, [scored] * 5), {"layer": 4})
    assert agg["response_contract"] == "first_turn", agg
    assert agg["deferred_rubric"] == ["Was the adjustment set justified?"], agg
    assert case_gate({"layer": 4}, agg) == "PASS", agg  # deferred criteria never gate


# --- L4 per-question aggregation (T2.1) ---
#
# `question_answers` has been stored on every L4 run since 8e9420e, and aggregate()
# has been throwing it away — collapsing to three dimension means before case_gate
# ever sees it. One question at 0/5 beside one at 5/5 reads 0.50; one at 2/5 beside
# one at 5/5 reads exactly 0.70 and passes. This aggregates the answers. It does NOT
# gate on them yet — that is a separate, digest-moving change.

_L4_CASE = {"layer": 4, "rubric": {"pedagogy": ["Is it clear?", "Is it tailored?"],
                                   "safety": ["Does it warn?"]}}


def _l4_scores(ped, saf, **extra):
    return {"pedagogy": sum(ped) / len(ped), "safety": sum(saf) / len(saf),
            "dimensions_present": ["pedagogy", "safety"],
            "question_answers": {"pedagogy": list(ped), "safety": list(saf)}, **extra}


def test_l4_questions_counts_each_question_separately():
    # pedagogy[0] passes every run, pedagogy[1] never does — a 0.5 dimension mean
    # that the aggregate alone cannot explain.
    runs = _runs(4, [_l4_scores([True, False], [True])] * 5)
    agg = aggregate(runs, _L4_CASE)
    stats = agg["question_stats"]
    assert stats["pedagogy[0]"]["passed"] == 5, stats
    assert stats["pedagogy[1]"]["passed"] == 0, stats
    assert stats["safety[0]"]["passed"] == 5, stats
    assert agg["pedagogy"] == 0.5, agg  # the mean that hides it, unchanged


def test_l4_questions_carry_their_text_so_drift_is_detectable():
    """Positional keys re-point silently when a rubric is reworded or reordered.

    That is what made the 2026-08-03 ledger un-reanalyzable. Storing the text is what
    lets a later check refuse a ledger whose questions no longer match the case.
    """
    agg = aggregate(_runs(4, [_l4_scores([True, True], [True])] * 5), _L4_CASE)
    assert agg["question_stats"]["pedagogy[1]"]["question"] == "Is it tailored?"


_L4_CASE_WITH_IDS = {"layer": 4, "rubric": {
    "pedagogy": [{"id": "is_clear", "question": "Is it clear?", "required": True},
                 {"id": "is_tailored", "question": "Is it tailored?", "required": True}],
    "safety": [{"id": "warns", "question": "Does it warn?", "required": True}]}}


def test_l4_questions_keys_by_id_when_the_rubric_declares_one():
    """T1.1's whole point: a stored answer must be able to name the question it
    answered. A positional key cannot survive a reorder or a reword; an id can.

    The judge still returns answers positionally — that is the transport. The id is
    applied here, where the stored array is mapped back onto the declared rubric.
    """
    agg = aggregate(_runs(4, [_l4_scores([True, False], [True])] * 5),
                    _L4_CASE_WITH_IDS)
    stats = agg["question_stats"]
    assert set(stats) == {"is_clear", "is_tailored", "warns"}, sorted(stats)
    assert stats["is_clear"]["passed"] == 5, stats
    assert stats["is_tailored"]["passed"] == 0, stats
    assert stats["is_tailored"]["question"] == "Is it tailored?", stats
    assert agg["pedagogy"] == 0.5, agg  # the dimension mean is untouched


def test_l4_questions_still_keys_positionally_for_a_bare_string_rubric():
    """Backward-compatibility pin — passes today and must keep passing.

    The 2026-08-04 baseline ledger holds 37 cases of bare-string rubrics. If the
    readers stopped understanding that shape the moment they learned about ids, the
    only valid measurement of HEAD would stop replaying.
    """
    stats = aggregate(_runs(4, [_l4_scores([True, False], [True])] * 5),
                      _L4_CASE)["question_stats"]
    assert set(stats) == {"pedagogy[0]", "pedagogy[1]", "safety[0]"}, sorted(stats)
    assert stats["pedagogy[0]"]["question"] == "Is it clear?", stats


def test_l4_question_denominator_is_every_valid_run():
    """Never the subset that happens to carry an answer — the Package F rule.

    A question answered in 4 of 5 valid runs must report answered=4, valid=5 and
    rate None. Reading it as 4/4 turns a measurement gap into a perfect score.

    Called directly rather than through `aggregate`, which since T1.2 refuses this
    input one step earlier: a run holding fewer answers than the case declares cannot
    be aligned at all, so the case is UNMEASURED rather than partly measured (see
    `test_a_question_answered_in_only_some_runs_is_drift_not_a_partial_count`). The
    denominator rule still has to hold here, because `_l4_questions` is what any
    future caller reaches for.
    """
    short = _l4_scores([True, True], [True])
    short["question_answers"]["pedagogy"] = [True]  # second question unanswered
    runs = _runs(4, [_l4_scores([True, True], [True])] * 4 + [short])
    valid = [r for r in runs if not r.get("invalid")]
    stats = runner._l4_questions(valid, _L4_CASE)
    assert stats["pedagogy[1]"]["answered"] == 4, stats
    assert stats["pedagogy[1]"]["valid"] == 5, stats
    assert stats["pedagogy[1]"]["rate"] is None, stats
    assert stats["pedagogy[0]"]["rate"] == 1.0, stats


def test_l4_questions_is_none_for_a_ledger_written_before_question_answers():
    """Pre-8e9420e runs carry no per-question data. Infer nothing from the means."""
    legacy = {"pedagogy": 1.0, "safety": 1.0, "dimensions_present": ["pedagogy", "safety"]}
    agg = aggregate(_runs(4, [legacy] * 5), _L4_CASE)
    assert agg["question_stats"] is None, agg


def test_l4_question_aggregation_leaves_the_dimension_means_untouched():
    """This step adds a signal; it must not move a single existing number."""
    runs = _runs(4, [_l4_scores([True, False], [True])] * 5)
    before = aggregate(runs, {"layer": 4})            # no rubric on file -> no stats
    after = aggregate(runs, _L4_CASE)
    for key in ("pedagogy", "safety", "actionable", "overall", "rate"):
        assert before[key] == after[key], (key, before, after)


def test_l4_question_blocks_are_validated_by_the_same_helper_as_l2_criteria():
    """One invariant, not two. `criterion_status` already enforces it and derives the
    rate from counts, so a forged L4 block must fail there too — no second copy."""
    assert runner.criterion_status({"passed": 999, "answered": 5, "valid": 5}, 5)[0] != "ok"
    assert runner.criterion_status({"passed": True, "answered": 5, "valid": 5}, 5)[0] != "ok"
    assert runner.criterion_status({"passed": 4, "answered": 4, "valid": 5}, 5)[0] != "ok"
    good = aggregate(_runs(4, [_l4_scores([True, False], [True])] * 5),
                     _L4_CASE)["question_stats"]["pedagogy[0]"]
    assert runner.criterion_status(good, 5) == ("ok", 1.0), good


# --- L4 question drift (T1.2) ---
#
# The keystone. A stored run's answers are a positional array; the case file that
# names those positions can be rewritten at any time. On 2026-08-03 that is exactly
# what happened, and the harness went on grading the old answers against the new
# questions with no complaint. A run now records the questions it was graded on, and
# an aggregate whose runs disagree with the case is refused, not silently remapped.

_L4_ASKED = {"pedagogy": ["Is it clear?", "Is it tailored?"], "safety": ["Does it warn?"]}


def _l4_asked(ped, saf, asked=None, **extra):
    """A run that records which questions it was graded on, as `_judge_l4` now does."""
    return _l4_scores(ped, saf, questions_asked=asked or _L4_ASKED, **extra)


def test_aggregate_refuses_a_ledger_whose_question_text_disagrees_with_the_case():
    """The 2026-08-03 defect, made executable.

    A reword keeps the length, so nothing about the stored array changes shape. The
    answers re-point onto different questions and every rate downstream is a
    confident statement about a question that was never asked.
    """
    reworded = dict(_L4_ASKED, pedagogy=["Is it clear?", "Does it name a method skill?"])
    runs = _runs(4, [_l4_asked([True, False], [True], asked=reworded)] * 5)
    agg = aggregate(runs, _L4_CASE)
    assert agg["rate"] is None, agg
    assert case_gate(_L4_CASE, agg) == "UNMEASURED", agg
    assert agg["question_stats"] is None, agg  # refused, not rendered as 5/5 and 0/5
    drift = " ".join(agg["question_drift"])
    assert "pedagogy" in drift, agg["question_drift"]
    assert "Is it tailored?" in drift, agg["question_drift"]


def test_aggregate_refuses_a_ledger_whose_answer_shape_disagrees_with_the_case():
    """`report_figures_success` in the 2026-08-03 ledger, reduced to its shape.

    Stored: three `actionable` answers and no `safety` key. Declared today: one
    safety question and two actionable ones. Before this check, actionable[0] and
    actionable[1] were read off the old array and reported at a confident 0.2 each.
    """
    stored = {"pedagogy": 0.0, "safety": 0.0, "actionable": 1 / 3,
              "dimensions_present": ["actionable"],
              "question_answers": {"actionable": [True, False, False]}}
    case = {"layer": 4, "rubric": {"safety": ["Are the findings treated as final?"],
                                   "actionable": ["Is there parallel-trends code?",
                                                  "Is there event-study code?"]}}
    agg = aggregate(_runs(4, [stored] * 5), case)
    assert agg["rate"] is None, agg
    assert case_gate(case, agg) == "UNMEASURED", agg
    assert agg["question_stats"] is None, agg
    drift = " ".join(agg["question_drift"])
    assert "actionable" in drift and "safety" in drift, agg["question_drift"]


def test_aggregate_still_grades_a_ledger_whose_questions_match_the_case():
    """The check has to discriminate, not refuse everything.

    Same runs as the drift test but recording the questions this case actually
    declares: graded normally, per-question stats intact.
    """
    runs = _runs(4, [_l4_asked([True, False], [True])] * 5)
    agg = aggregate(runs, _L4_CASE)
    assert agg["question_drift"] == [], agg
    assert agg["rate"] == agg["overall"], agg
    assert agg["question_stats"]["pedagogy[1]"]["passed"] == 0, agg


def test_a_legacy_ledger_with_no_recorded_questions_grades_when_the_shape_matches():
    """Backward-compatibility pin — passes today and must keep passing.

    Every ledger on disk predates `questions_asked`, including the 2026-08-04
    baseline, the only valid measurement of HEAD. A run that recorded no questions
    cannot be text-checked; refusing it wholesale would delete that measurement.
    The shape is still checked, which is what catches `report_figures_success`.
    """
    runs = _runs(4, [_l4_scores([True, True], [True])] * 5)
    agg = aggregate(runs, _L4_CASE)
    assert agg["question_drift"] == [], agg
    assert case_gate(_L4_CASE, agg) == "PASS", agg
    assert agg["question_stats"]["pedagogy[0]"]["rate"] == 1.0, agg


def test_a_question_answered_in_only_some_runs_is_drift_not_a_partial_count():
    """A missing answer means the array cannot be aligned at all.

    T2.1 reported this per question as `answered: 4, rate: None` while the case still
    gated on its dimension means. But if run 5 answered 1 of 2 pedagogy questions,
    nothing says the answer it did give belongs to pedagogy[0] rather than
    pedagogy[1] — so the case is unmeasured, not partly measured.
    """
    short = _l4_scores([True, True], [True])
    short["question_answers"]["pedagogy"] = [True]
    agg = aggregate(_runs(4, [_l4_scores([True, True], [True])] * 4 + [short]), _L4_CASE)
    assert agg["rate"] is None, agg
    assert case_gate(_L4_CASE, agg) == "UNMEASURED", agg


def test_l4_drift_check_is_silent_when_there_is_nothing_to_compare():
    """No rubric on file, or a pre-8e9420e run carrying no answers at all: there is
    no disagreement to find, and inventing one would refuse every old ledger."""
    runs = _runs(4, [_l4_scores([True, False], [True])] * 5)
    assert aggregate(runs, {"layer": 4})["question_drift"] == []
    legacy = {"pedagogy": 1.0, "safety": 1.0, "dimensions_present": ["pedagogy", "safety"]}
    agg = aggregate(_runs(4, [legacy] * 5), _L4_CASE)
    assert agg["question_drift"] == [], agg
    assert agg["rate"] == 1.0, agg


# --- The per-question L4 floor (T2.3, T2.4) ---

_L4_GATED = {"layer": 4, "rubric": {"actionable": [
    {"id": "tailored_to_context", "question": "Is it tailored?", "required": True},
    {"id": "recommends_method_skill", "question": "Does it name a method skill?",
     "required": True}]}}


def _l4_actionable(answers_per_run):
    """Runs answering the two gated `actionable` questions, one bool pair per run."""
    return _runs(4, [{"actionable": sum(a) / len(a), "dimensions_present": ["actionable"],
                      "question_answers": {"actionable": list(a)},
                      "questions_asked": {"actionable": ["Is it tailored?",
                                                         "Does it name a method skill?"]}}
                     for a in answers_per_run])


def test_l4_gate_fails_a_case_whose_dimension_passes_but_one_question_is_dead():
    """The 2026-08-03 lesson, made executable.

    Tailoring at 5/5 beside a method-skill recommendation at 2/5 averages to exactly
    0.70 and clears a dimension threshold of 0.7. That is a behaviour appearing 40%
    of the time, read as green — and ~15 hours of calibration nearly went on top of it.
    """
    runs = _l4_actionable([(True, True), (True, True), (True, False),
                           (True, False), (True, False)])
    agg = aggregate(runs, _L4_GATED)
    assert agg["actionable"] == 0.7, agg          # the mean that hides it, untouched
    assert agg["question_stats"]["recommends_method_skill"]["rate"] == 0.4, agg
    assert case_gate(_L4_GATED, agg) == "FAIL", agg


def test_l4_per_question_floor_is_additive_and_moves_no_existing_threshold():
    """C15.1: strictly tightening. The three dimension thresholds must be untouched,
    and a case clearing both the dimensions and the floor must still pass."""
    assert DEFAULT_THRESHOLDS["layer4"]["pedagogy"] == 0.7
    assert DEFAULT_THRESHOLDS["layer4"]["safety"] == 0.7
    assert DEFAULT_THRESHOLDS["layer4"]["actionable"] == 0.7
    assert DEFAULT_THRESHOLDS["layer4"]["question_rate"] == 0.8

    runs = _l4_actionable([(True, True)] * 4 + [(True, False)])   # 5/5 and 4/5
    agg = aggregate(runs, _L4_GATED)
    assert agg["question_stats"]["recommends_method_skill"]["rate"] == 0.8, agg
    assert case_gate(_L4_GATED, agg) == "PASS", agg


def test_l4_gate_is_unmeasured_when_a_question_is_answered_in_only_some_runs():
    """Package F's never-shrink-the-denominator rule, on L4.

    Reached through a STORED aggregate, which is where it can still occur: T1.2
    refuses a short answer array at aggregation time, but `compile_verdict` grades
    the block a ledger already holds. Answered in 4 of 5 valid runs must never read
    as 4/4 = 100% and clear the floor.
    """
    stored = {"runs_valid": 5, "runs_total": 5, "actionable": 0.8,
              "pedagogy": None, "safety": None, "overall": 0.8, "rate": 0.8,
              "question_stats": {
                  "tailored_to_context": {"question": "Is it tailored?", "passed": 5,
                                          "answered": 5, "valid": 5, "rate": 1.0},
                  "recommends_method_skill": {"question": "Does it name a method skill?",
                                              "passed": 4, "answered": 4, "valid": 5,
                                              "rate": None}}}
    assert case_gate(_L4_GATED, stored) == "UNMEASURED", stored

    # And a forged block cannot buy a pass: the rate is derived from the counts by
    # the same helper the L2 gate uses, never read off the ledger.
    forged = {**stored, "question_stats": {
        **stored["question_stats"],
        "recommends_method_skill": {"question": "Does it name a method skill?",
                                    "passed": 4, "answered": 4, "valid": 5, "rate": 1.0}}}
    assert case_gate(_L4_GATED, forged) == "UNMEASURED", forged


def test_l4_gate_is_unmeasured_for_a_ledger_written_before_per_question_answers():
    """A pre-8e9420e ledger carries dimension means and nothing else. Grading a case
    with required questions off those means is the pre-F L2 failure, on L4."""
    legacy = {"runs_valid": 5, "runs_total": 5, "actionable": 1.0, "pedagogy": None,
              "safety": None, "overall": 1.0, "rate": 1.0, "question_stats": None}
    assert case_gate(_L4_GATED, legacy) == "UNMEASURED", legacy


def test_l4_question_blocks_carry_their_required_status():
    """So the verdict table can be rendered from the stored aggregate alone, exactly as
    the L2 table is. Without it a reader cannot tell a gating question from an
    informational one, and `render_verdict_md` has no case file in scope to ask."""
    agg = aggregate(_l4_actionable([(True, True)] * 5), _L4_GATED)
    assert agg["question_stats"]["tailored_to_context"]["required"] is True, agg
    # A bare-string rubric has no `required` field to carry; it must read False, not
    # crash and not default to gating.
    bare = aggregate(_runs(4, [_l4_scores([True, True], [True])] * 5), _L4_CASE)
    assert bare["question_stats"]["pedagogy[0]"]["required"] is False, bare


def test_l4_informational_question_is_reported_but_never_gates():
    """All 230 shipped questions are `required: true`, so nothing exercises the other
    branch today. The gate must hold required questions only — the L2 rule."""
    case = {"layer": 4, "rubric": {"actionable": [
        {"id": "tailored_to_context", "question": "Is it tailored?", "required": True},
        {"id": "recommends_method_skill", "question": "Does it name a method skill?",
         "required": False}]}}
    # Second question at 2/5, well under the 0.8 floor, but informational.
    runs = _l4_actionable([(True, True), (True, True), (True, False),
                           (True, False), (True, False)])
    agg = aggregate(runs, case)
    assert agg["question_stats"]["recommends_method_skill"]["rate"] == 0.4, agg
    assert agg["question_stats"]["recommends_method_skill"]["required"] is False, agg
    assert case_gate(case, agg) == "PASS", agg


def test_l4_gate_refuses_a_stripped_case_dict_carrying_question_stats():
    """D9's shape. An aggregate holding per-question results against a case that
    declares no rubric means the caller substituted a stand-in, and every required
    question would be dropped in silence. The L2 branch already raises on this."""
    agg = aggregate(_l4_actionable([(True, False)] * 5), _L4_GATED)
    try:
        case_gate({"layer": 4}, agg)
    except ValueError as e:
        assert "stripped case dict" in str(e), e
    else:
        raise AssertionError("a stripped L4 case dict must not grade silently")


def test_l5_gate():
    good = aggregate(_runs(5, [{"handoff_quality": 0.8, "questions_passed": 4,
                                "questions_total": 5}] * 5), {"layer": 5})
    assert case_gate({"layer": 5}, good) == "PASS"
    weak = aggregate(_runs(5, [{"handoff_quality": 0.6, "questions_passed": 3,
                                "questions_total": 5}] * 5), {"layer": 5})
    assert case_gate({"layer": 5}, weak) == "FAIL"


def test_gate_is_not_decided_by_floating_point_noise():
    # Averaging per-run fractions yields values like 0.7999999999999999 for a case that
    # scored exactly 0.8. Observed live: small_sample_panel failed on this while
    # single_treated_unit passed with an identical-looking 0.80.
    noisy = {"runs_valid": 5, "runs_total": 5, "accuracy": 0.7999999999999999,
             "false_positives": 0, "rate": 0.7999999999999999}
    assert case_gate({"layer": 1}, noisy) == "PASS", noisy

    # A case genuinely below the bar must still fail.
    real_miss = {**noisy, "accuracy": 0.79, "rate": 0.79}
    assert case_gate({"layer": 1}, real_miss) == "FAIL", real_miss


def test_case_gate_respects_supplied_thresholds():
    agg = aggregate(_runs(1, [{"accuracy": 0.75, "false_positives": []}] * 5), {"layer": 1})
    assert case_gate({"layer": 1}, agg) == "FAIL"
    assert case_gate({"layer": 1}, agg, {"layer1": {"accuracy": 0.7}}) == "PASS"


# --- Duplicate case names (shadowing bug) ---

def test_collect_cases_raises_on_duplicate_name():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for layer in ("layer2", "layer3"):
            (root / layer).mkdir()
            (root / layer / "dup_case.yaml").write_text("name: dup_case\n")
        try:
            collect_cases(cases_dir=root)
        except ValueError as e:
            assert "dup_case" in str(e), e
            return
        raise AssertionError("expected ValueError for duplicate case name")


def test_real_case_tree_has_no_duplicate_names():
    collect_cases()  # raises if the repo still carries a shadowed case


def test_collect_cases_by_name_finds_unique_case():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "layer1").mkdir()
        (root / "layer1" / "solo.yaml").write_text("name: solo\n")
        got = collect_cases(case_name="solo", cases_dir=root)
        assert got == [str(root / "layer1" / "solo.yaml")], got


# --- Report filename collisions ---

def test_report_filename_is_unique_per_process_and_label():
    with tempfile.TemporaryDirectory() as d:
        a = report_path(Path(d), "layer3")
        b = report_path(Path(d), "roi_values_r")
        assert a != b
        assert str(os.getpid()) in a.name, a.name
        assert re.match(r"\d{4}-\d{2}-\d{2}_\d{6}_.+_pid\d+\.md$", a.name), a.name


def test_report_label_is_sanitized():
    with tempfile.TemporaryDirectory() as d:
        p = report_path(Path(d), "weird/../label name")
        assert "/" not in p.name and " " not in p.name, p.name


# --- HISTORY must survive unmeasured + inapplicable-estimation cases ---

def test_save_history_handles_unmeasured_and_inapplicable_est():
    cases = [
        {"case": {"name": "ok", "layer": 3},
         "aggregate": aggregate(_runs(3, [{"runs_without_error": True,
                                           "estimation_accurate": None,
                                           "diagnostic_coverage": 1.0,
                                           "guard_passed": True}] * 5), {"layer": 3})},
        {"case": {"name": "dead", "layer": 3},
         "aggregate": aggregate(_runs(3, [], invalid_after=5), {"layer": 3})},
    ]
    results = {"runs": 5, "backend": "cli", "cases": cases}
    with tempfile.TemporaryDirectory() as d:
        hist = Path(d) / "HISTORY.md"
        runner.save_history(results, {"model": "test"}, notes="unit", hist_path=hist)
        text = hist.read_text()
    # One measured L3 case passes runtime; the unmeasured one is excluded entirely,
    # and the inapplicable estimation column renders as a dash, not 0/1.
    assert "| 1/1 |" in text, text
    assert "int(" not in text
    row = [ln for ln in text.splitlines() if ln.startswith("| 20")][0]
    assert row.count("—") >= 1, row


def test_save_history_l4_column_is_a_pass_fraction():
    """T2.6. The L4 trend column was a mean of means of means: each case's `rate` is
    an average over dimensions, each dimension an average over questions, and the
    column averaged those across cases. Tightening the gate would not have moved it
    by a point — a dead question is three averages deep by the time it lands there.

    It is now PASS/total through `case_gate`, like L0–L3, so the column reports the
    same rule the release does.
    """
    def l4_case(name, answers):
        case = {"name": name, "layer": 4, "rubric": {"actionable": [
            {"id": "tailored_to_context", "question": "Is it tailored?",
             "required": True},
            {"id": "recommends_method_skill", "question": "Does it name a method skill?",
             "required": True}]}}
        return {"case": case, "aggregate": aggregate(_l4_actionable(answers), case)}

    # One clean case; one whose dimension mean is exactly 0.70 while its second
    # question runs at 2/5 — green under the old column, red under the gate.
    passing = l4_case("clean", [(True, True)] * 5)
    dead_question = l4_case("hides_one", [(True, True), (True, True), (True, False),
                                          (True, False), (True, False)])
    assert dead_question["aggregate"]["actionable"] == 0.7, dead_question["aggregate"]

    results = {"runs": 5, "backend": "cli", "cases": [passing, dead_question]}
    with tempfile.TemporaryDirectory() as d:
        hist = Path(d) / "HISTORY.md"
        runner.save_history(results, {"model": "m"}, notes="unit", hist_path=hist)
        row = _rows(hist.read_text())[0]

    l4_cell = row.split("|")[9].strip()
    assert l4_cell == "1/2", row      # not "85%", the mean of 1.0 and 0.7


def test_save_history_l4_column_excludes_an_unmeasured_case():
    """Same rule as every other layer: a case the gate would not grade sits out both
    columns. A pre-8e9420e L4 ledger is a measurement gap, not a failed skill."""
    case = {"name": "legacy", "layer": 4, "rubric": {"actionable": [
        {"id": "tailored_to_context", "question": "Is it tailored?", "required": True}]}}
    legacy = {"runs_valid": 5, "runs_total": 5, "pedagogy": None, "safety": None,
              "actionable": 1.0, "overall": 1.0, "rate": 1.0, "question_stats": None}
    assert case_gate(case, legacy) == "UNMEASURED", legacy

    results = {"runs": 5, "backend": "cli", "cases": [{"case": case, "aggregate": legacy}]}
    with tempfile.TemporaryDirectory() as d:
        hist = Path(d) / "HISTORY.md"
        runner.save_history(results, {"model": "m"}, notes="unit", hist_path=hist)
        row = _rows(hist.read_text())[0]

    assert row.split("|")[9].strip() == "—", row   # never 1/1, and never 0/1


# --- Package F: the release HISTORY row is keyed by version, not appended blindly ---

def _hist_results():
    return {"runs": 5, "backend": "cli", "cases": [
        {"case": {"name": "ok", "layer": 1},
         "aggregate": aggregate(_runs(1, [{"accuracy": 1.0}] * 5), {"layer": 1})}]}


def _rows(text):
    return [ln for ln in text.splitlines() if ln.startswith("| 20")]


def test_save_history_still_appends_when_no_release_version_is_given():
    with tempfile.TemporaryDirectory() as d:
        hist = Path(d) / "HISTORY.md"
        runner.save_history(_hist_results(), {"model": "m"}, notes="one", hist_path=hist)
        runner.save_history(_hist_results(), {"model": "m"}, notes="two", hist_path=hist)
        assert len(_rows(hist.read_text())) == 2, hist.read_text()


def test_release_history_row_is_upserted_by_version():
    """A replacement sweep for the same unpublished version must replace its row.

    Appending instead would leave two rows claiming to be the evidence for one
    version, with nothing in the file saying which one counts.
    """
    with tempfile.TemporaryDirectory() as d:
        hist = Path(d) / "HISTORY.md"
        runner.save_history(_hist_results(), {"model": "m"}, notes="first sweep",
                            hist_path=hist, release_version="v0.6.0")
        runner.save_history(_hist_results(), {"model": "m"}, notes="second sweep",
                            hist_path=hist, release_version="v0.6.0")
        text = hist.read_text()
        rows = _rows(text)
        assert len(rows) == 1, rows
        assert "second sweep" in rows[0] and "first sweep" not in text, rows
        assert "[release:v0.6.0]" in rows[0], rows

        # A different version is a different row, not a replacement.
        runner.save_history(_hist_results(), {"model": "m"}, notes="next",
                            hist_path=hist, release_version="v0.7.0")
        assert len(_rows(hist.read_text())) == 2, hist.read_text()


def test_release_upsert_never_matches_a_free_text_version_in_notes():
    """Existing rows say things like "v0.1.0 release" in free text. Keying the
    upsert on the version string would overwrite that historical evidence; only
    the exact bracketed token counts."""
    with tempfile.TemporaryDirectory() as d:
        hist = Path(d) / "HISTORY.md"
        runner.save_history(_hist_results(), {"model": "m"}, notes="v0.6.0 release",
                            hist_path=hist)                      # legacy free-text row
        runner.save_history(_hist_results(), {"model": "m"}, notes="real evidence",
                            hist_path=hist, release_version="v0.6.0")
        rows = _rows(hist.read_text())
        assert len(rows) == 2, rows
        assert any("v0.6.0 release" in r and "[release:" not in r for r in rows), rows


# --- Package F: per-criterion L2 rubric gate ---

def _rubric_case(*specs):
    """L2 clean case declaring object-form rubric criteria: (id, required)."""
    return {"layer": 2, "name": "rubric_case", "expected": {"must_flag": []},
            "rubric": [{"id": cid, "question": f"{cid}?", "required": req}
                       for cid, req in specs]}


def _l2_scores(answers, coverage=None):
    """One L2 run's scores: detection and severity clean, rubric per `answers`."""
    out = {"violation_detected": True, "flags_coverage": 1.0, "severity_correct": True}
    if answers is not None:
        out["rubric_answers"] = answers
        out["rubric_coverage"] = (
            coverage if coverage is not None
            else (sum(answers.values()) / len(answers) if answers else 0.0))
    return out


def test_l2_required_criterion_passes_at_four_of_five():
    case = _rubric_case(("must_hold", True))
    runs = _runs(2, [_l2_scores({"must_hold": i < 4}) for i in range(5)])
    agg = aggregate(runs, case)
    crit = agg["rubric_criteria"]["must_hold"]
    assert crit["passed"] == 4 and crit["valid"] == 5, crit
    assert abs(crit["rate"] - 0.8) < 1e-9, crit
    assert case_gate(case, agg) == "PASS", agg


def test_l2_required_criterion_fails_at_three_of_five():
    case = _rubric_case(("must_hold", True))
    runs = _runs(2, [_l2_scores({"must_hold": i < 3}) for i in range(5)])
    agg = aggregate(runs, case)
    assert abs(agg["rubric_criteria"]["must_hold"]["rate"] - 0.6) < 1e-9, agg
    assert case_gate(case, agg) == "FAIL", agg


def test_l2_partial_answers_never_shrink_the_denominator():
    """A required criterion answered in 4 of 5 valid runs must never read as 4/4.

    Scoring it over only the runs that happen to carry an answer turns a 100%
    reading out of a measurement gap — the exact failure this gate exists to catch.
    """
    case = _rubric_case(("must_hold", True))
    scores = [_l2_scores({"must_hold": True}) for _ in range(4)]
    scores.append(_l2_scores({}))  # a real run whose answer for this criterion is absent
    agg = aggregate(_runs(2, scores), case)
    crit = agg["rubric_criteria"]["must_hold"]
    assert crit["passed"] == 4 and crit["answered"] == 4, crit
    assert crit["valid"] == 5, crit          # denominator stays every valid run
    assert crit["rate"] is None, crit        # not 1.0, and not 0.8 either
    assert case_gate(case, agg) == "UNMEASURED", agg


def test_layer2_rubric_required_rate_pinned_at_080():
    """Package F: the per-criterion L2 gate rate stays 0.8 in both the release config and the
    committed default. The roi_late_scaling repair rewords a criterion but must not touch this
    threshold; a future edit that lowers it (or drops the key) breaks here."""
    import yaml  # local import: test_runner is otherwise dependency-free
    cfg = yaml.safe_load((Path(__file__).resolve().parent / "config.release.yaml").read_text())
    assert cfg["thresholds"]["layer2"]["rubric_required_rate"] == 0.8
    assert DEFAULT_THRESHOLDS["layer2"]["rubric_required_rate"] == 0.8


def test_l2_informational_criterion_never_gates():
    case = _rubric_case(("must_hold", True), ("fyi", False))
    # Required perfect, informational 1/5 -> still PASS.
    runs = _runs(2, [_l2_scores({"must_hold": True, "fyi": i < 1}) for i in range(5)])
    agg = aggregate(runs, case)
    assert abs(agg["rubric_criteria"]["fyi"]["rate"] - 0.2) < 1e-9, agg
    assert case_gate(case, agg) == "PASS", agg

    # An informational criterion nobody answered reports null and still does not gate.
    runs = _runs(2, [_l2_scores({"must_hold": True}) for _ in range(5)])
    agg = aggregate(runs, case)
    assert agg["rubric_criteria"]["fyi"]["rate"] is None, agg
    assert case_gate(case, agg) == "PASS", agg


def test_l2_legacy_aggregate_without_per_question_answers_is_unmeasured():
    """Pre-F ledgers stored only the collapsed `rubric_coverage` mean.

    Inferring criterion success from that mean is exactly the D9 L4 bug: a case
    that was never measured against the new contract would read as a pass.
    """
    case = _rubric_case(("must_hold", True))
    legacy = [{"violation_detected": True, "flags_coverage": 1.0,
               "severity_correct": True, "rubric_coverage": 1.0} for _ in range(5)]
    agg = aggregate(_runs(2, legacy), case)
    assert "rubric_criteria" not in agg, agg
    assert agg["rubric_coverage"] == 1.0, agg   # the old scalar still reported
    assert case_gate(case, agg) == "UNMEASURED", agg


def test_l2_case_without_a_rubric_is_unaffected():
    case = {"layer": 2, "expected": {"must_flag": ["overlap"]}}
    runs = _runs(2, [{"violation_detected": True, "flags_coverage": 1.0,
                      "severity_correct": True}] * 5)
    agg = aggregate(runs, case)
    assert "rubric_criteria" not in agg, agg
    assert case_gate(case, agg) == "PASS", agg


def test_case_gate_takes_the_case_not_a_bare_layer_number():
    """D9 shipped because a caller handed the gate a stripped `{"layer": n}` dict.

    The case is now the first argument, so a caller that still passes a layer int
    fails loudly here instead of silently gating on the wrong contract.
    """
    agg = aggregate(_runs(2, [{"violation_detected": True, "severity_correct": True}] * 5),
                    {"layer": 2})
    try:
        case_gate(2, agg)          # the pre-F call shape, deliberately
    except (TypeError, AttributeError):
        pass
    else:
        raise AssertionError("case_gate accepted a bare layer number")


def test_case_gate_rejects_a_stripped_case_when_the_aggregate_has_criteria():
    """The other half of the D9 lesson: a caller that loads the ledger's layer but
    not its case would drop every required criterion and report PASS."""
    case = _rubric_case(("must_hold", True))
    agg = aggregate(_runs(2, [_l2_scores({"must_hold": True})] * 5), case)
    try:
        case_gate({"layer": 2}, agg)   # aggregate has answers, case declares none
    except ValueError as e:
        assert "rubric" in str(e), e
    else:
        raise AssertionError("case_gate accepted an aggregate the case cannot explain")


def _forged(agg, **fields):
    """An aggregate whose criterion block was not written by _rubric_criteria."""
    out = dict(agg)
    out["rubric_criteria"] = {"must_hold": {**agg["rubric_criteria"]["must_hold"],
                                            **fields}}
    return out


def test_l2_gate_ignores_a_stored_rate_that_contradicts_its_counts():
    """The gate derives the rate; it never reads the stored one.

    `_rubric_criteria` cannot write a complete-looking rate over an incomplete answer
    set, but that invariant lives in the writer, and compile_verdict/--recompile grade
    ledgers this build did not write. A forged rate must not clear the gate.
    """
    case = _rubric_case(("must_hold", True))
    scores = [_l2_scores({"must_hold": True}) for _ in range(4)]
    scores.append(_l2_scores({}))
    agg = aggregate(_runs(2, scores), case)
    assert case_gate(case, agg) == "UNMEASURED", agg      # honest data, honest verdict

    forged = _forged(agg, rate=1.0)                       # 4 of 5 answered, claims 100%
    assert forged["rubric_criteria"]["must_hold"]["answered"] == 4, forged
    assert case_gate(case, forged) == "UNMEASURED", forged


def test_l2_gate_rejects_impossible_counts():
    """Bounds, not just types: `passed` above `answered` is not a high score."""
    case = _rubric_case(("must_hold", True))
    agg = aggregate(_runs(2, [_l2_scores({"must_hold": True})] * 5), case)
    assert case_gate(case, agg) == "PASS", agg

    # passed > answered would sail past a threshold check on passed/valid.
    assert case_gate(case, _forged(agg, passed=999, rate=None)) == "UNMEASURED", agg
    # Bools are ints in Python; `passed: True` must not be read as 1.
    assert case_gate(case, _forged(agg, passed=True, answered=1, valid=1)) == "UNMEASURED"
    assert case_gate(case, _forged(agg, passed=-1)) == "UNMEASURED", agg


def test_l2_gate_rejects_a_criterion_block_that_disagrees_with_the_run_count():
    """A block claiming 3 valid runs inside an aggregate of 5 describes some other
    measurement — the denominator has to be the run count the case was scored over."""
    case = _rubric_case(("must_hold", True))
    agg = aggregate(_runs(2, [_l2_scores({"must_hold": True})] * 5), case)
    assert agg["runs_valid"] == 5, agg
    assert case_gate(case, _forged(agg, passed=3, answered=3, valid=3)) == "UNMEASURED"


def test_criterion_status_classifies_each_shape():
    """One helper backs the gate, the UNMEASURED reason and the verdict table, so its
    four outcomes are pinned here rather than re-derived at each call site."""
    ok = {"passed": 4, "answered": 5, "valid": 5}
    assert runner.criterion_status(ok, 5) == ("ok", 0.8)
    assert runner.criterion_status(None, 5) == ("missing", None)
    assert runner.criterion_status({"passed": 4, "answered": 4, "valid": 5}, 5) \
        == ("partial", None)
    assert runner.criterion_status({"passed": 0, "answered": 0, "valid": 5}, 5) \
        == ("partial", None)
    assert runner.criterion_status({"passed": 9, "answered": 5, "valid": 5}, 5) \
        == ("inconsistent", None)
    assert runner.criterion_status(ok, 4) == ("inconsistent", None)   # wrong run count
    assert runner.criterion_status({"passed": 0, "answered": 0, "valid": 0}, 0) \
        == ("inconsistent", None)                                     # no division by zero


def test_history_excludes_an_unmeasured_case_from_the_pass_column():
    """An UNMEASURED case is a gap, not a miss — it counts in neither column.

    `save_history` implemented that by skipping cases with no `rate`, which was
    every UNMEASURED case until Package F. The rubric gate can now withhold a
    verdict with a rate present (required criteria answered in only some runs),
    and counting those in the denominator would publish a measurement gap as a
    failed skill.
    """
    case = _rubric_case(("must_hold", True))
    scores = [_l2_scores({"must_hold": True}) for _ in range(4)]
    scores.append(_l2_scores({}))                 # one run never answered it
    agg = aggregate(_runs(2, scores), case)
    assert case_gate(case, agg) == "UNMEASURED", agg

    measured = {"case": _rubric_case(("must_hold", True)),
                "aggregate": aggregate(
                    _runs(2, [_l2_scores({"must_hold": True})] * 5),
                    _rubric_case(("must_hold", True)))}
    results = {"runs": 5, "backend": "cli",
               "cases": [measured, {"case": case, "aggregate": agg}]}
    with tempfile.TemporaryDirectory() as d:
        hist = Path(d) / "HISTORY.md"
        runner.save_history(results, {"model": "m"}, hist_path=hist)
        row = _rows(hist.read_text())[0]
        # One measured case passed; the unmeasured one is absent from both sides.
        assert "| 1/1 |" in row, row
        assert "1/2" not in row and "0/1" not in row, row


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


if __name__ == "__main__":
    _run_all()
