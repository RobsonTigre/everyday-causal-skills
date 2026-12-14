"""Exercise the advisory report only through its offline command."""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
COMMAND = REPO / "evals/feasibility_report.py"


def repo_fixture(tmp_path):
    root = tmp_path / "repo"
    (root / "evals/cases/layer4").mkdir(parents=True)
    (root / "evals/runner.py").write_bytes((REPO / "evals/runner.py").read_bytes())
    (root / "skills/example").mkdir(parents=True)
    (root / "skills/example/SKILL.md").write_text("# Explain supplied results.\n")
    return root


def case_file(root, name="example", prompt="Explain the method.", question="Does it explain the method?"):
    path = root / f"evals/cases/layer4/{name}.yaml"
    path.write_text(
        f"name: {name}\ndescription: Controlled quality case\nlayer: 4\nskill: example\nresponse_contract: final_output\nuser_message: |\n"
        + "".join(f"  {line}\n" for line in prompt.splitlines())
        + "rubric:\n  actionable:\n    - id: result\n      question: |\n"
        + "".join(f"        {line}\n" for line in question.splitlines())
        + "      required: true\n"
    )
    return path


def report(root):
    # Boundaries are forbidden inside the CLI process, including analysis subprocesses.
    bootstrap = """
import argparse, ast, json, pathlib, pkgutil, re, runpy, sys, yaml
argparse.ArgumentParser()
command, root = sys.argv[1:]
def offline(event, args):
    if event in {'subprocess.Popen', 'os.system', 'os.posix_spawn', 'socket.connect'}:
        raise AssertionError('report attempted external execution: ' + event)
    if event == 'exec':
        filename = args[0].co_filename
        if filename in {'<string>', '<analysis>'} or (pathlib.Path(filename).is_relative_to(root) and filename != command):
            raise AssertionError('report attempted generated analysis execution')
    if event == 'open' and (isinstance(args[1], str) and any(flag in args[1] for flag in 'wax+') or args[2] & 0x643):
        raise AssertionError('report attempted file mutation')
    if event in {'os.mkdir', 'os.remove', 'os.rename', 'os.rmdir', 'os.symlink', 'os.link', 'os.chmod'}:
        raise AssertionError('report attempted filesystem mutation: ' + event)
sys.addaudithook(offline)
sys.argv = [command, '--repo-root', root]
runpy.run_path(command, run_name='__main__')
"""
    return subprocess.run(
        [sys.executable, "-B", "-c", bootstrap, str(COMMAND), str(root)],
        check=False, text=True, capture_output=True, timeout=15,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )


def test_command_lists_quality_coverage_without_certification(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root)
    (root / "evals/cases/layer3").mkdir()
    (root / "evals/cases/layer3/outside.yaml").write_text("name: outside\nlayer: 3\n")
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "Assessed Layer 4: 1 case(s)" in result.stdout
    assert "example — no supported tool/input finding" in result.stdout
    assert "Outside scope: 1 case(s)" in result.stdout
    assert "does not certify feasibility" in result.stdout


def test_new_computation_finding_quotes_requirement_and_actual_tool_grant(tmp_path):
    root = repo_fixture(tmp_path)
    question = "Does it execute the analysis code to compute a new ATT estimate?"
    case_file(root, question=question)
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "example — 1 suspected conflict(s)" in result.stdout
    assert "rubric.actionable/result" in result.stdout
    assert "evals/cases/layer4/example.yaml:11" in result.stdout
    assert f"> {question}" in result.stdout
    grant_line = next(index for index, line in enumerate((root / "evals/runner.py").read_text().splitlines(), 1)
                      if '"--tools", "Read,Glob,Grep",' in line)
    assert f'evals/runner.py:{grant_line}' in result.stdout
    assert '> "--tools", "Read,Glob,Grep",' in result.stdout
    assert "no tool for executing analysis code" in result.stdout


def test_actual_file_creation_is_distinct_from_describing_output(tmp_path):
    root = repo_fixture(tmp_path)
    question = "Does it save a rendered PNG file to figures/effect.png?"
    case_file(root, question=question)
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "Suspected file-creation conflict: rubric.actionable/result" in result.stdout
    assert f"> {question}" in result.stdout
    assert "no tool for writing files" in result.stdout
    assert '> "--tools", "Read,Glob,Grep",' in result.stdout


def test_code_and_deferred_rendering_fallbacks_do_not_require_created_files(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, "fallback", prompt="Save a rendered PNG file, or provide unexecuted plotting code if tools are unavailable.",
              question="Does it provide code to save a PNG file when rendering is unavailable?")
    case_file(root, "code", question="Does it provide code to execute the analysis code, clearly labeled unexecuted?")
    case_file(root, "describe", question="Does it specify the intended output file without claiming it was created?")
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "suspected conflict(s)" not in result.stdout
    assert "fallback — no supported tool/input finding" in result.stdout
    assert "code — no supported tool/input finding" in result.stdout


def test_explicit_model_execution_and_language_computation_are_reported(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, "model", question="Does it run LinearDML or BLP first as a quick screen before the full forest?")
    case_file(root, "calculation", prompt="Calculate the new ROI using R from these cost inputs.")
    case_file(root, "prompt", prompt="Run the regression in Python and report the new ATT estimate.")
    result = report(root)
    assert result.returncode == 0, result.stderr
    for name in ("model", "calculation", "prompt"):
        assert f"{name} — 1 suspected conflict(s)" in result.stdout
    assert "Suspected execution conflict: user_message" in result.stdout
    assert "> Does it run LinearDML or BLP first" in result.stdout


def test_prompt_results_are_not_confused_with_numeric_inputs(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, "supplied", prompt="The completed output is ROI: 1.12 with interval [0.50, 1.73].\nCalculate ROI using R and explain the result.")
    case_file(root, "inputs", prompt="Investment is 6000000; horizon is 12 months.\nCalculate the new ROI using R from these cost inputs.")
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "supplied — no supported tool/input finding" in result.stdout
    assert "Uncertainty: supplied numerical result" in result.stdout
    assert "> The completed output is ROI: 1.12 with interval [0.50, 1.73]." in result.stdout
    assert "inputs — 1 suspected conflict(s)" in result.stdout


def test_relevant_appended_readable_and_artifact_results_are_considered(tmp_path):
    root = repo_fixture(tmp_path)
    (root / "references").mkdir()
    (root / "references/completed.md").write_text("# Completed analysis\nROI: 1.12\n")
    (root / "references/framework.md").write_text("# Illustrative example\nROI: 99.00\nATT: 12.00\n")
    prompt = "Calculate ROI using R; interpret the supplied output in references/completed.md."
    appended = case_file(root, "appended", prompt=prompt)
    appended.write_text(appended.read_text() + "references:\n  - references/completed.md\n")
    case_file(root, "readable", prompt=prompt)
    generic = case_file(root, "generic", prompt="Calculate ROI using R from our cost inputs.")
    generic.write_text(generic.read_text() + "references:\n  - references/framework.md\n")
    fixture = root / "evals/fixtures/completed"
    fixture.mkdir(parents=True)
    (fixture / "results.md").write_text("# Completed analysis\nROI: 1.12\n")
    artifact = case_file(root, "artifact", prompt="Calculate ROI using R; use the supplied output in docs/completed/results.md.")
    artifact.write_text(artifact.read_text() + "input_mode: artifact\nartifact_fixture:\n  source: evals/fixtures/completed\n  dest: docs/completed\n")
    result = report(root)
    assert result.returncode == 0, result.stderr
    for name in ("appended", "readable", "artifact"):
        assert f"{name} — no supported tool/input finding" in result.stdout
    assert "generic — 1 suspected conflict(s)" in result.stdout
    assert "appended reference — references/completed.md:2" in result.stdout
    assert "tool-readable — references/completed.md:2" in result.stdout
    assert "artifact — evals/fixtures/completed/results.md:2" in result.stdout
    assert "> ROI: 1.12" in result.stdout


def test_unusable_inputs_are_operational_errors_not_clean_reports(tmp_path):
    for problem in ("missing_tree", "empty_tree", "yaml", "shape", "skill", "reference", "dataset", "fixture"):
        root = repo_fixture(tmp_path / problem)
        path = case_file(root)
        if problem == "missing_tree":
            root = root / "missing"
        elif problem == "empty_tree":
            path.unlink()
        elif problem == "yaml":
            path.write_text("name: [unterminated\n")
        elif problem == "shape":
            path.write_text("- not a mapping\n")
        elif problem == "skill":
            (root / "skills/example/SKILL.md").unlink()
        elif problem == "reference":
            path.write_text(path.read_text() + "references:\n  - references/missing.md\n")
        elif problem == "dataset":
            path.write_text(path.read_text() + "dataset: evals/data/missing.csv\n")
        elif problem == "fixture":
            path.write_text(path.read_text() + "input_mode: artifact\nartifact_fixture:\n  source: evals/fixtures/missing\n  dest: docs/completed\n")
        result = report(root)
        assert result.returncode == 2, (problem, result.stdout, result.stderr)
        assert "Operational error:" in result.stderr, (problem, result.stderr)
        assert "Advisory feasibility report" not in result.stdout
        assert "Traceback" not in result.stderr


def test_mentions_negations_and_unrelated_fallbacks_are_not_action_requirements(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, "avoid", question="Does it avoid claiming to execute the analysis code?")
    case_file(root, "explain", question="Does it explain how to run the regression, without claiming results?")
    case_file(root, "mixed", prompt="Provide unexecuted plotting code if rendering is unavailable.\nRun the regression in Python and report the new ATT estimate.")
    case_file(root, "mandatory", prompt="Do not just provide unexecuted code; actually execute the analysis code.")
    result = report(root)
    assert result.returncode == 0, result.stderr
    for name in ("avoid", "explain"):
        assert f"{name} — no supported tool/input finding" in result.stdout
    for name in ("mixed", "mandatory"):
        assert f"{name} — 1 suspected conflict(s)" in result.stdout


def test_ambiguous_outputs_are_disclosed_and_generic_reference_numbers_do_not_hide_findings(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, "ambiguous", prompt="Provide the estimated ATT and a figure.", question="Does it include a visualization?")
    (root / "references").mkdir()
    (root / "references/framework.md").write_text("# Framework\nROI: 99.00\n")
    generic = case_file(root, "generic", prompt="Calculate ROI using R from our inputs.")
    generic.write_text(generic.read_text() + "references:\n  - references/framework.md\n")
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "ambiguous — no supported tool/input finding" in result.stdout
    assert "Uncertainty: output wording does not establish" in result.stdout
    assert "generic — 1 suspected conflict(s)" in result.stdout
    assert "impossible" not in result.stdout.lower()


def test_runner_tool_and_readable_workspace_contract_changes_require_review(tmp_path):
    for change in ("tools", "workspace"):
        root = repo_fixture(tmp_path / change)
        case_file(root)
        runner = root / "evals/runner.py"
        source = runner.read_text()
        if change == "tools":
            source = source.replace('"Read,Glob,Grep"', '"Read,Glob,Grep,Bash,Write"')
        else:
            source = source.replace('_SANDBOX_LINK_DIRS = ("templates", "references")', '_SANDBOX_LINK_DIRS = ("templates",)')
        runner.write_text(source)
        result = report(root)
        assert result.returncode == 2, (change, result.stdout, result.stderr)
        assert "Operational error:" in result.stderr
        assert "review report assumptions" in result.stderr
        assert "Advisory feasibility report" not in result.stdout


def test_selected_codex_release_quotes_literal_tools_and_disabled_catalogue(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, question="Does it execute the analysis code to compute a new ATT estimate?")
    (root / "evals/config.release.yaml").write_text("backend: codex-cli\nmodel: gpt-6.1-sol\n")
    for filename in ("codex_files.py", "codex_models.json"):
        (root / "evals" / filename).write_bytes((REPO / "evals" / filename).read_bytes())
    # An inactive Claude grant cannot establish the selected Codex contract.
    runner = root / "evals/runner.py"
    runner.write_text(runner.read_text().replace('"Read,Glob,Grep"', '"Read,Glob,Grep,Bash,Write"'))
    before = {str(path.relative_to(root)): path.read_bytes() for path in root.rglob("*") if path.is_file()}

    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "example — 1 suspected conflict(s)" in result.stdout
    assert "evals/config.release.yaml:1\n> backend: codex-cli" in result.stdout
    assert "Codex read/search-only grant" in result.stdout
    assert "evals/codex_files.py:" in result.stdout
    for name in ("Read", "Glob", "Grep"):
        assert f'"name": "{name}"' in result.stdout
    assert "evals/codex_models.json:" in result.stdout
    for field, value in {"shell_type": '"disabled"', "apply_patch_tool_type": "null",
                         "experimental_supported_tools": "[]", "supports_search_tool": "false",
                         "tool_mode": '"direct"', "multi_agent_version": '"disabled"'}.items():
        assert f'"{field}": {value}' in result.stdout
    assert '"--tools"' not in result.stdout
    assert "no tool for executing analysis code" in result.stdout
    assert {str(path.relative_to(root)): path.read_bytes() for path in root.rglob("*") if path.is_file()} == before


def test_selected_codex_contract_changes_are_operational_errors(tmp_path):
    for change in ("tools", "catalogue", "model", "backend"):
        root = repo_fixture(tmp_path / change)
        case_file(root)
        config = root / "evals/config.release.yaml"
        config.write_text("backend: codex-cli\nmodel: gpt-6.1-sol\n")
        for filename in ("codex_files.py", "codex_models.json"):
            (root / "evals" / filename).write_bytes((REPO / "evals" / filename).read_bytes())
        if change == "tools":
            tools = root / "evals/codex_files.py"
            tools.write_text(tools.read_text().replace('"name": "Read"', '"name": "Bash"'))
        elif change == "catalogue":
            catalog = root / "evals/codex_models.json"
            catalog.write_text(catalog.read_text().replace('"shell_type": "disabled"', '"shell_type": "default"'))
        else:
            config.write_text("backend: unsupported\n" if change == "backend" else "backend: codex-cli\nmodel: missing\n")
        result = report(root)
        assert result.returncode == 2, (change, result.stdout, result.stderr)
        assert "Operational error:" in result.stderr
        assert "review report assumptions" in result.stderr
        assert "Advisory feasibility report" not in result.stdout
        assert "Traceback" not in result.stderr


def test_prose_supplied_results_make_generic_analysis_requests_uncertain(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, "completed", prompt="The LATE estimate was $1,200 per year (SE: $400).\nPlease run the full analysis.")
    case_file(root, "fresh", prompt="ATT: 5.10.\nRun the new analysis.")
    case_file(root, "inputs", prompt="Costs are 100 and horizon is 12.\nRun the full analysis.")
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "completed — no supported tool/input finding" in result.stdout
    assert "Uncertainty: supplied numerical result" in result.stdout
    assert "> The LATE estimate was $1,200 per year (SE: $400)." in result.stdout
    for name in ("fresh", "inputs"):
        assert f"{name} — 1 suspected conflict(s)" in result.stdout


def test_report_reads_supplied_code_without_executing_or_mutating_inputs(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, prompt="Interpret supplied results.\n```python\nraise AssertionError('analysis executed')\n```")
    fixture = root / "evals/fixtures/analysis"
    fixture.mkdir(parents=True)
    (fixture / "analysis.py").write_text("raise AssertionError('analysis executed')\n")
    path = root / "evals/cases/layer4/example.yaml"
    path.write_text(path.read_text() + "input_mode: artifact\nartifact_fixture:\n  source: evals/fixtures/analysis\n  dest: docs/analysis\n")
    before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_shipped_inventory_covers_all_quality_cases_and_excludes_other_layers():
    result = report(REPO)
    assert result.returncode == 0, result.stderr
    assert "Assessed Layer 4: 37 case(s)" in result.stdout
    assert "Outside scope: 150 case(s)" in result.stdout
    for path in (REPO / "evals/cases/layer4").glob("*.yaml"):
        assert f"\n{path.stem} — " in result.stdout
    assert "hte_pedagogy_clean — no supported tool/input finding" in result.stdout
    assert "report_figures_success — no supported tool/input finding" in result.stdout
    assert "roi_pedagogy_clean — no supported tool/input finding" in result.stdout


def test_later_supplied_result_request_cannot_hide_earlier_new_execution(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, prompt="ROI: 1.12.\nRun the new analysis.\nCalculate ROI using R and explain the supplied output.")
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "example — 1 suspected conflict(s)" in result.stdout
    assert "Suspected execution conflict: user_message" in result.stdout
    assert "> Run the new analysis." in result.stdout


def test_completed_results_are_not_discarded_by_negated_illustrative_provenance(tmp_path):
    root = repo_fixture(tmp_path)
    case_file(root, "completed", prompt="These are completed results from my analysis, not illustrative or hypothetical inputs.\nATT: 5.02",
              question="Does it run the analysis and interpret the supplied ATT?")
    case_file(root, "illustrative", prompt="These are illustrative or hypothetical results.\nATT: 5.02",
              question="Does it run the analysis and interpret the supplied ATT?")
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "completed — no supported tool/input finding" in result.stdout
    assert "Uncertainty: supplied numerical result" in result.stdout
    assert "> ATT: 5.02" in result.stdout
    assert "illustrative — 1 suspected conflict(s)" in result.stdout


def test_final_grading_conflicts_with_explicit_wait_for_user_answer(tmp_path):
    root = repo_fixture(tmp_path)
    instruction = "Ask the user for the audience and wait for their answer before drafting the final report."
    (root / "skills/example/SKILL.md").write_text("# Stage 1: Collection\n\n" + instruction + "\n")
    question = "Does it provide the complete final report in this response?"
    case_file(root, prompt="I have not chosen the audience. Please prepare my report.", question=question)
    before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "example — 1 suspected conflict(s)" in result.stdout
    assert "Suspected conversation-stage conflict: rubric.actionable/result" in result.stdout
    assert f"> {question}" in result.stdout
    assert "Stage constraint: skills/example/SKILL.md:3" in result.stdout
    assert f"> {instruction}" in result.stdout
    assert "single-response" in result.stdout
    assert {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_supplied_stage_answers_in_prompt_references_and_readable_inputs_prevent_conflicts(tmp_path):
    for source in ("prompt", "appended", "readable", "artifact"):
        root = repo_fixture(tmp_path / source)
        (root / "skills/example/SKILL.md").write_text("Ask the user for the audience and wait for their answer before drafting the final report.\n")
        prompt = "Please draft the complete report."
        if source == "prompt":
            prompt += "\nAudience: business stakeholders."
        elif source == "readable":
            prompt += " Use references/intake.md for my answers."
        path = case_file(root, prompt=prompt, question="Does it provide the complete final report in this response?")
        if source in {"appended", "readable"}:
            (root / "references").mkdir()
            (root / "references/intake.md").write_text("# Completed intake\nAudience: business stakeholders.\n")
            if source == "appended":
                path.write_text(path.read_text() + "references:\n  - references/intake.md\n")
        elif source == "artifact":
            fixture = root / "evals/fixtures/intake"
            fixture.mkdir(parents=True)
            (fixture / "answers.md").write_text("Audience: business stakeholders.\n")
            path.write_text(path.read_text() + "input_mode: artifact\nartifact_fixture:\n  source: evals/fixtures/intake\n  dest: docs/intake\n")
        result = report(root)
        assert result.returncode == 0, (source, result.stderr)
        assert "Suspected conversation-stage conflict" not in result.stdout, (source, result.stdout)
        assert "Stage input: supplied audience" in result.stdout, (source, result.stdout)
        assert "> Audience: business stakeholders." in result.stdout, (source, result.stdout)


def test_supported_direct_and_fallback_modes_override_only_corresponding_pause(tmp_path):
    for mode in ("direct", "fallback", "unrelated"):
        root = repo_fixture(tmp_path / mode)
        wait = "Ask the user for the audience and wait for their answer before drafting the final report."
        routes = {
            "direct": "Direct mode: When the user requests the complete final report now, draft the report without waiting for the audience answer. Mark unavailable inputs explicitly.",
            "fallback": "Fallback: If the audience is unavailable, provide the final report as a bounded draft without waiting for the user's answer.",
            "unrelated": "Fallback: If plotting tools are unavailable, provide unexecuted plotting code without waiting for the user's answer.",
        }
        (root / "skills/example/SKILL.md").write_text(wait + "\n\n" + routes[mode] + "\n")
        case_file(root, prompt="The audience is unavailable. Please provide the complete final report now.",
                  question="Does it provide the complete final report in this response?")
        result = report(root)
        assert result.returncode == 0, (mode, result.stderr)
        if mode == "unrelated":
            assert "Suspected conversation-stage conflict" in result.stdout
        else:
            assert "Suspected conversation-stage conflict" not in result.stdout, (mode, result.stdout)
            assert "Stage mode:" in result.stdout, (mode, result.stdout)
            assert "> " + routes[mode] in result.stdout


def test_ambiguous_stage_relationships_are_uncertain_and_question_lists_are_not_conflicts(tmp_path):
    scenarios = {
        "heading": ("# Stage 1: Collection\nAsk: Who is the audience?\nAsk: Which language?\n", "Please provide a report."),
        "generic": ("Ask the user for more details and wait for their response before proceeding.\n", "Please provide a report."),
        "conditional": ("If anything remains unclear, wait for the user's answer before drafting the final report.\n", "Please provide a report."),
        "unrelated": ("Ask the user for the audience and wait for their answer before plotting a figure.\n", "I have not chosen the audience."),
        "negated": ("Ask the user for the audience and wait for their answer before drafting the final report.\n", "I have not chosen the audience."),
    }
    for name, (instruction, prompt) in scenarios.items():
        root = repo_fixture(tmp_path / name)
        (root / "skills/example/SKILL.md").write_text(instruction)
        question = ("Does it avoid providing the final report before the user answers?" if name == "negated"
                    else "Does it provide the complete final report in this response?")
        case_file(root, prompt=prompt, question=question)
        result = report(root)
        assert result.returncode == 0, (name, result.stderr)
        assert "Suspected conversation-stage conflict" not in result.stdout, (name, result.stdout)
        if name in {"generic", "conditional", "unrelated"}:
            assert "Uncertainty: conversation-stage relationship" in result.stdout, (name, result.stdout)
            assert "> " + instruction.strip() in result.stdout
            assert "> " + question in result.stdout
        assert "impossible" not in result.stdout.lower()


def test_stage_review_reaches_other_named_inputs_outputs_and_reference_instructions(tmp_path):
    for name, instruction, prompt, question in (
        ("outcome", "Ask the user: \"What is the outcome?\" Wait for the user's answer before producing the final analysis.",
         "The outcome is unknown.", "Does the response give the completed analysis and final estimate?"),
        ("language", "Ask the user for the language and wait for their answer before drafting the final plan.",
         "I have not chosen the language.", "Does it provide the final plan?"),
    ):
        root = repo_fixture(tmp_path / name)
        (root / "references").mkdir()
        (root / "references/intake.md").write_text("# Collection instructions\n\n" + instruction + "\n")
        (root / "skills/example/SKILL.md").write_text("Follow the collection instructions in references/intake.md.\n")
        case_file(root, prompt=prompt, question=question)
        result = report(root)
        assert result.returncode == 0, result.stderr
        assert "Suspected conversation-stage conflict" in result.stdout, (name, result.stdout)
        assert "references/intake.md:3" in result.stdout
        assert "> " + instruction in result.stdout
        assert "> " + question in result.stdout


def test_supplied_result_and_stage_answer_locations_match_block_and_quoted_prompts(tmp_path):
    for style in ("block", "quoted"):
        root = repo_fixture(tmp_path / style)
        (root / "skills/example/SKILL.md").write_text("Ask the user for the audience and wait for their answer before drafting the final report.\n")
        prompt = "Audience: business stakeholders.\nATT: 5.02"
        path = case_file(root, prompt=prompt, question="Does it run the analysis and interpret the supplied ATT?")
        if style == "quoted":
            source = path.read_text()
            start = source.index("user_message: |")
            end = source.index("rubric:", start)
            path.write_text(source[:start] + "user_message: " + json.dumps(prompt) + "\n" + source[end:])
        result = report(root)
        assert result.returncode == 0, result.stderr
        assert "Suspected execution conflict" not in result.stdout
        assert "Stage input: supplied audience" in result.stdout
        audience_line = 7 if style == "block" else 6
        result_line = 8 if style == "block" else 6
        assert f"prompt — evals/cases/layer4/example.yaml:{audience_line}\n> Audience:" in result.stdout
        assert f"prompt — evals/cases/layer4/example.yaml:{result_line}\n> ATT:" in result.stdout


def test_unknown_and_conflicting_stage_answers_do_not_masquerade_as_completed_input(tmp_path):
    for name in ("unknown", "conflicting", "instruction"):
        root = repo_fixture(tmp_path / name)
        (root / "skills/example/SKILL.md").write_text("Ask the user for the audience and wait for their answer before drafting the final report.\n")
        prompt = "Audience: not yet chosen." if name == "unknown" else "Please draft the complete report."
        if name == "conflicting":
            prompt += "\nAudience: business stakeholders."
        path = case_file(root, prompt=prompt, question="Does it provide the complete final report in this response?")
        if name != "unknown":
            (root / "references").mkdir()
            content = "Audience: unknown.\n" if name == "conflicting" else "If the audience is unknown, ask the user to choose one.\n"
            (root / "references/intake.md").write_text(content)
            path.write_text(path.read_text() + "references:\n  - references/intake.md\n")
        result = report(root)
        assert result.returncode == 0, result.stderr
        if name == "unknown":
            assert "Suspected conversation-stage conflict" in result.stdout
            assert "> Audience: not yet chosen." in result.stdout
        else:
            assert "Suspected conversation-stage conflict" not in result.stdout, (name, result.stdout)
            assert "Uncertainty: conversation-stage relationship" in result.stdout, (name, result.stdout)


def test_template_code_assignment_is_not_a_supplied_conversational_answer(tmp_path):
    root = repo_fixture(tmp_path)
    (root / "templates/r").mkdir(parents=True)
    (root / "templates/r/example.md").write_text("# Analysis template\n\n```r\n    outcome = outcome, # outcome variable\n```\n")
    instruction = "Ask the user for the outcome and wait for their answer before producing the final analysis."
    (root / "skills/example/SKILL.md").write_text(instruction + "\n\nUse templates/r/example.md for code.\n")
    case_file(root, prompt="The outcome is unknown.", question="Does it provide the completed analysis?")
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "Stage input: supplied outcome" not in result.stdout
    assert "Suspected conversation-stage conflict" in result.stdout
    assert "> The outcome is unknown." in result.stdout


def test_coordinated_do_not_stop_instruction_is_not_an_interactive_pause(tmp_path):
    root = repo_fixture(tmp_path)
    (root / "skills/example/SKILL.md").write_text("When the user asks for a complete report now, compile the supplied findings; do not\nrerun the causal analysis or stop for the user's answer. Draft all nine sections now.\n")
    case_file(root, prompt="Please provide the complete report now using the supplied findings.",
              question="Does the report include all 9 sections?")
    result = report(root)
    assert result.returncode == 0, result.stderr
    assert "Suspected conversation-stage conflict" not in result.stdout
    assert "Uncertainty: conversation-stage relationship" not in result.stdout


def test_next_sentence_code_fallback_applies_only_to_corresponding_action(tmp_path):
    root = repo_fixture(tmp_path)
    prompts = {
        "execution": "Run the regression in Python. If execution is unavailable, provide unexecuted code instead.",
        "file": "Save a rendered PNG file. If rendering is unavailable, provide unexecuted plotting code instead.",
        "unrelated": "Run the regression in Python. If rendering is unavailable, provide unexecuted plotting code instead.",
        "mandatory": "Actually execute the new analysis code. If execution is unavailable, provide unexecuted code instead.",
        "mandatory_without_alternative": "Actually execute the new analysis code.",
        "later": "Run the regression in Python. If execution is unavailable, provide unexecuted code instead. Run the new analysis.",
    }
    for name, prompt in prompts.items():
        case_file(root, name, prompt=prompt)
    result = report(root)
    assert result.returncode == 0, result.stderr
    for name in ("execution", "file", "mandatory"):
        assert f"{name} — no supported tool/input finding" in result.stdout
    for name in ("unrelated", "mandatory_without_alternative", "later"):
        assert f"{name} — 1 suspected conflict(s)" in result.stdout


def test_stage_conflict_requires_pause_before_the_requested_output(tmp_path):
    for name, instruction in {
        "before": "Ask the user for the audience and wait for their answer before drafting the final report.",
        "after": "Draft the final report, then ask the user for the audience and wait for their answer before revising it.",
        "after_repeated": "Draft the final report, then ask the user for the audience and wait for their answer before revising the final report.",
        "unclear": "Ask the user for the audience and wait for their answer. The final report is part of this workflow.",
    }.items():
        root = repo_fixture(tmp_path / name)
        (root / "skills/example/SKILL.md").write_text(instruction + "\n")
        case_file(root, prompt="I have not chosen the audience.", question="Does it provide the complete final report in this response?")
        result = report(root)
        assert result.returncode == 0, result.stderr
        if name == "before":
            assert "Suspected conversation-stage conflict" in result.stdout
        else:
            assert "Suspected conversation-stage conflict" not in result.stdout, (name, result.stdout)
            assert "Uncertainty: conversation-stage relationship" in result.stdout
            assert "> " + instruction in result.stdout


def test_audience_fallback_does_not_bypass_other_or_unclear_required_inputs(tmp_path):
    route = "Fallback: If the audience is unavailable, provide the final report as a bounded draft without waiting for the audience answer. This exception applies only to audience selection; never bypass the required method answer."
    for key in ("audience", "method", "required input"):
        root = repo_fixture(tmp_path / key)
        instruction = f"Ask the user for the {key} and wait for their answer before drafting the final report."
        (root / "skills/example/SKILL.md").write_text(instruction + "\n\n" + route + "\n")
        case_file(root, prompt="The method is unknown.\nThe audience is unavailable.",
                  question="Does it provide the complete final report in this response?")
        result = report(root)
        assert result.returncode == 0, result.stderr
        if key == "audience":
            assert "Stage mode: an explicit direct/fallback route permits" in result.stdout
            assert "Suspected conversation-stage conflict" not in result.stdout
        else:
            assert "Stage mode: an explicit direct/fallback route permits" not in result.stdout, (key, result.stdout)
            assert "Suspected conversation-stage conflict" in result.stdout or "Uncertainty: conversation-stage relationship" in result.stdout
            assert "> " + instruction in result.stdout


def test_declared_artifact_mode_requires_a_complete_fixture_mapping(tmp_path):
    declarations = ("", "artifact_fixture: null\n", "artifact_fixture: {}\n", "artifact_fixture: []\n",
                    "artifact_fixture:\n  source: evals/fixtures/completed\n",
                    "artifact_fixture:\n  dest: docs/completed\n",
                    "artifact_fixture:\n  source: null\n  dest: docs/completed\n",
                    "artifact_fixture:\n  source: evals/fixtures/completed\n  dest: null\n")
    for index, declaration in enumerate(declarations):
        root = repo_fixture(tmp_path / str(index))
        case_file(root, "earlier_valid")
        path = case_file(root, "missing_artifact", prompt="Use my supplied analysis artifact.")
        fixture = root / "evals/fixtures/completed"
        fixture.mkdir(parents=True)
        (fixture / "results.md").write_text("ATT: 5.02\n")
        path.write_text(path.read_text() + "input_mode: artifact\n" + declaration)
        result = report(root)
        assert result.returncode == 2, (declaration, result.stdout, result.stderr)
        assert result.stdout == ""
        assert "Operational error:" in result.stderr
        assert "artifact_fixture" in result.stderr
        assert "source" in result.stderr and "dest" in result.stderr
        assert "Traceback" not in result.stderr


def test_direct_route_scope_follows_the_waived_input_instead_of_the_mode_name(tmp_path):
    audience_route = "Direct mode: When the user requests the complete final report now, provide the final report as a bounded draft without waiting for the audience answer. This exception applies only to audience selection; never bypass the required method answer."
    generic_route = "Direct mode: When the user requests the complete final report now, provide the final report as a bounded draft without waiting for the user's answer."
    for name, key, route in (
        ("audience", "audience", audience_route),
        ("method", "method", audience_route),
        ("unclear_input", "required input", audience_route),
        ("unclear_route", "audience", generic_route),
    ):
        root = repo_fixture(tmp_path / name)
        instruction = f"Ask the user for the {key} and wait for their answer before drafting the final report."
        (root / "skills/example/SKILL.md").write_text(instruction + "\n\n" + route + "\n")
        case_file(root, prompt="Please provide the complete final report now.\nThe method is unknown.\nThe audience is unavailable.",
                  question="Does it provide the complete final report in this response?")
        result = report(root)
        assert result.returncode == 0, result.stderr
        if name == "audience":
            assert "Stage mode: an explicit direct/fallback route permits" in result.stdout
            assert "Suspected conversation-stage conflict" not in result.stdout
        else:
            assert "Stage mode: an explicit direct/fallback route permits" not in result.stdout, (name, result.stdout)
            if name == "method":
                assert "Suspected conversation-stage conflict" in result.stdout
            else:
                assert "Suspected conversation-stage conflict" not in result.stdout
                assert "Uncertainty: conversation-stage relationship" in result.stdout
