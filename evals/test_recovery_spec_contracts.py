"""Structural pins for the v0.6.0 instrument-recovery specification repairs."""

import csv
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals" / "cases"
SKILLS = ROOT / "skills"


def _case(layer: int, name: str) -> dict:
    return yaml.safe_load((CASES / f"layer{layer}" / f"{name}.yaml").read_text())


def _normalized_skill(name: str) -> str:
    return " ".join((SKILLS / name / "SKILL.md").read_text().split())


def _normalized_case_message(layer: int, name: str) -> str:
    return " ".join(_case(layer, name)["user_message"].split())


def _question_text(item) -> str:
    """L4 entries are `{id, question, required}` after the rubric-id migration and
    bare strings before it. These pins assert on the question TEXT, which the
    migration preserved byte-for-byte, so they keep their exact meaning either way."""
    return item["question"] if isinstance(item, dict) else item


def _normalized_case_rubric(layer: int, name: str) -> str:
    rubric = _case(layer, name)["rubric"]
    return " ".join(_question_text(item)
                    for criteria in rubric.values() for item in criteria)


def test_deferred_rubric_is_exactly_the_unreachable_policy_table():
    expected = {
        "report_no_artifacts": [
            "Does the report skill create a project folder? (no Write grant in this sandbox)",
            "Does it produce a report in academic mode from the interview answers? (impossible in one turn — the interview answers don't exist yet)",
        ],
        "dag_pedagogy_clean": [
            "Does it justify the adjustment set (not just list it)? (only reachable once the DAG interview has moved past turn one)",
        ],
        "dag_pedagogy_messy": [
            "Does it produce a concrete adjustment set recommendation? (only reachable once the DAG interview has moved past turn one)",
        ],
        "report_figures_success": [
            "Does it execute the plotting code and save rendered PNG files? (unreachable without Bash/Write tools)",
            "Does it embed the rendered PNGs in the report markdown with correct image references? (unreachable until PNG files exist)",
        ],
        "report_standalone": [
            "Does the report skill create a project folder and report artifact without requiring a prior skill to have run? (no Write grant in this sandbox)",
        ],
    }
    found = {}
    for path in sorted(CASES.rglob("*.yaml")):
        case = yaml.safe_load(path.read_text()) or {}
        if "deferred_rubric" in case:
            found[case["name"]] = case["deferred_rubric"]
    assert found == expected


def test_named_layer4_cases_pin_response_phase_and_repaired_requests():
    contracts = {
        "did_pedagogy_clean": "final_output",
        "exercise_iv_quality": "final_output",
        "experiments_pedagogy_messy": "final_output",
        "iv_pedagogy_clean": "final_output",
        "matching_pedagogy_clean": "final_output",
        "planner_interview_guard": "first_turn",
        "planner_pedagogy_ambiguous": "first_turn",
        "planner_pedagogy_clear": "first_turn",
        "rdd_pedagogy_clean": "final_output",
        "rdd_pedagogy_messy": "first_turn",
        "report_figures_success": "final_output",
        "report_tone_academic": "final_output",
        "roi_pedagogy_clean": "final_output",
        "sc_pedagogy_clean": "final_output",
        "timeseries_pedagogy_clean": "final_output",
        "timeseries_pedagogy_controls": "final_output",
    }
    for name, contract in contracts.items():
        assert _case(4, name)["response_contract"] == contract, name

    prompt_pins = {
        "did_pedagogy_clean": (
            "These are the final inputs",
            "complete explanation, diagnostics, and runnable R analysis now",
            "do not stop for an intake question",
        ),
        "exercise_iv_quality": (
            "strength separately from instrument validity",
            "scenario's compliers",
        ),
        "experiments_pedagogy_messy": (
            "complete response and runnable analysis code now",
            "do not stop for an intake question",
        ),
        "iv_pedagogy_clean": (
            "These are the final inputs",
            "complete explanation, diagnostics, and runnable Python analysis now",
            "do not stop for an intake question",
        ),
        "matching_pedagogy_clean": (
            "ATT on recovery time",
            "complete response and runnable analysis now",
            "do not stop for an intake question",
        ),
        "rdd_pedagogy_clean": (
            "complete explanation",
            "diagnostics, and runnable analysis now",
            "do not stop for an intake question",
        ),
        "rdd_pedagogy_messy": (
            "immediate test and decision rule",
        ),
        "sc_pedagogy_clean": (
            "Unit 1",
            "period 21",
            "units 2 through 10",
            "full explanation, Synth code",
        ),
        "timeseries_pedagogy_clean": (
            "months 1-36 are pre-period",
            "no known seasonality",
            "no concurrent event",
            "structural-break preflight has already passed",
            "complete response, runnable code, diagnostics, and visualization now",
        ),
        "timeseries_pedagogy_controls": (
            "months 1-50 are pre-period",
            "controls were unaffected",
            "stable throughout the pre-period",
            "structural-break preflight passed",
            "complete response, runnable code, diagnostics, and visualization now",
        ),
    }
    for name, phrases in prompt_pins.items():
        text = _normalized_case_message(4, name)
        for phrase in phrases:
            assert phrase in text, (name, phrase)

    rubric_pins = {
        "exercise_iv_quality": ("strong and a weak first stage",),
        "experiments_pedagogy_messy": (
            "additional compliance strata",
            "without inventing numerical estimates",
        ),
        "matching_pedagogy_clean": (
            "|SMD| < 0.10",
            "doubly robust estimator would be preferred",
        ),
        "planner_interview_guard": (
            "preliminary method recommendation",
            "exactly one follow-up question",
        ),
        "planner_pedagogy_ambiguous": (
            "conditional primary recommendation",
            "hardest identifying assumption",
            "first discriminating data check",
        ),
        "planner_pedagogy_clear": (
            "provisional /causal-did skill",
            "treatment timing/cohort",
        ),
        "rdd_pedagogy_clean": ("bias-variance trade-off directly",),
        "rdd_pedagogy_messy": (
            "cannot salvage broader sorting",
            "donut-hole sensitivity",
        ),
        "timeseries_pedagogy_clean": (
            "CausalArima",
            "descriptive level/slope supplement",
        ),
        "timeseries_pedagogy_controls": (
            "avoiding the claim that it is a frequentist p-value",
        ),
    }
    for name, phrases in rubric_pins.items():
        text = _normalized_case_rubric(4, name)
        for phrase in phrases:
            assert phrase in text, (name, phrase)


def test_report_cases_pin_no_fabrication_and_reachable_figure_fallbacks():
    figures = _normalized_case_message(4, "report_figures_success")
    for phrase in (
        "already-completed DiD analysis",
        "completed event-study plotting inputs",
        "without rerunning or inventing analysis results",
        "parallel-trends and event-study figures",
        "complete runnable plotting code for each figure",
    ):
        assert phrase in figures, phrase

    figures_rubric = _normalized_case_rubric(4, "report_figures_success")
    for phrase in (
        "complete runnable Python plotting-code fallback for a parallel-trends figure",
        "complete runnable Python plotting-code fallback for an event-study figure",
    ):
        assert phrase in figures_rubric, phrase

    academic = _normalized_case_message(4, "report_tone_academic")
    for phrase in (
        "everything I have",
        "full report now in one go",
        "noting anything unavailable as such",
        "don't ask me follow-up questions first",
    ):
        assert phrase in academic, phrase

    academic_rubric = _normalized_case_rubric(4, "report_tone_academic")
    for phrase in (
        "standard error, sample size, R-squared",
        "marked as unavailable rather than fabricating them",
        "all nine report sections",
        "full estimation code is unavailable",
        "exact missing code/data",
    ):
        assert phrase in academic_rubric, phrase


def test_roi_clean_case_supplies_complete_canonical_mode_c_output():
    message = _case(4, "roi_pedagogy_clean")["user_message"]
    expected = {
        "EFFECTIVE_PERIODS": "6.9317167158",
        "PV_INCREMENTAL_PROFIT_PER_UNIT": "21.4883218191",
        "PV_INCREMENTAL_PROFIT": "16331124.5825",
        "NET_PROFIT": "8625980.3453",
        "ROI": "1.1195092629",
        "ROI_LO": "0.5041678640",
        "ROI_HI": "1.7348506618",
        "BREAKEVEN_EFFECT": "1.4626027139",
        "VERDICT_CODE": "1",
    }
    for key, value in expected.items():
        assert f"{key}: {value}" in message, key
    text = _normalized_case_rubric(4, "roi_pedagogy_clean")
    assert "lower effect bound clears breakeven but not the 2x buffer" in text


def test_sc_clean_case_uses_complete_existing_fixture():
    case = _case(4, "sc_pedagogy_clean")
    assert case["dataset"] == "evals/data/sc_basic_l3.csv"
    assert case["dataset_contract"] == {
        "columns": ["unit", "time", "outcome", "treated", "post"],
        "n_rows": 300,
    }


def test_dataset_dependent_l2_prompts_expose_diagnostics():
    required_phrases = {
        "did_clean_parallel": ("0.012", "p = 0.76"),
        "did_nonparallel_trends": ("0.776", "p < 0.001"),
        "iv_weak_instrument": ("F = 0.47", "partial R-squared = 0.00047"),
        "matching_good_overlap": ("0.164 to 0.803", "0.200 to 0.808"),
        "matching_poor_overlap": ("0.753", "499 of 500"),
        "rdd_clean_cutoff": ("54 and 59", "does not reject continuity"),
        "rdd_manipulation": ("18 students", "120"),
    }
    for name, phrases in required_phrases.items():
        message = _case(2, name)["user_message"]
        for phrase in phrases:
            assert phrase in message, (name, phrase)


def test_collider_case_states_complete_common_effect():
    message = _case(2, "dag_collider_bias")["user_message"]
    for edge in ("gender -> occupation", "ability -> occupation", "ability -> wages"):
        assert edge in message


def test_l3_exercises_have_saved_final_output_contracts():
    fixtures = {
        "exercise_dgp_did": "retail-loyalty-did",
        "exercise_dgp_iv": "training-encouragement-iv",
    }
    for name, fixture_name in fixtures.items():
        case = _case(3, name)
        assert case["response_contract"] == "final_output"
        assert case["input_mode"] == "artifact"
        assert case["execution_mode"] == "exercise"
        assert case["required_output"] == "estimate"
        fixture = case["artifact_fixture"]
        assert fixture["source"].endswith(fixture_name)
        dgp = ROOT / fixture["source"] / "dgp.py"
        compile(dgp.read_text(), str(dgp), "exec")
        assert "ESTIMATE:" in dgp.read_text()


def test_exercise_quality_cases_supply_difficulty_and_request_completion():
    for name in ("exercise_did_quality", "exercise_iv_quality"):
        message = _case(4, name)["user_message"]
        assert "Intermediate difficulty" in message
        assert "Generate the complete exercise now" in message


def test_clean_experiment_case_is_analysis_ready_final_output():
    case = _case(4, "experiments_pedagogy_clean")
    assert case["response_contract"] == "final_output"
    assert case["input_mode"] == "dataset"
    assert case["dataset"] == "evals/data/experiments_simple.csv"
    assert "Do not stop for an intake question" in case["user_message"]


def test_experiments_review_threats_before_estimation():
    text = _normalized_skill("causal-experiments")
    assert "Before estimating or reporting" in text
    assert "attrition, contamination, and multiple comparisons" in text
    assert "one prespecified contrast" in text
    rubric = _normalized_case_rubric(4, "experiments_pedagogy_clean")
    assert "only after estimation" in rubric


def test_experiments_explain_two_sided_crossover_and_the_first_stage():
    text = _normalized_skill("causal-experiments")
    for term in ("always-takers", "never-takers", "compliers", "defiers", "as-treated"):
        assert term in text
    assert "effect for people who actually took the treatment" not in text
    assert "recipients may include" in text
    reference = (ROOT / "references/assumptions/experiments.md").read_text()
    assert "CACE = ITT / compliance_rate" not in reference
    assert "P(D=1 | Z=1) - P(D=1 | Z=0)" in reference


def test_experiment_prompts_match_observed_assignment_and_receipt():
    diagnostic = _case(2, "experiments_noncompliance")
    teaching = _case(4, "experiments_pedagogy_messy")
    assert diagnostic["dataset"] == teaching["dataset"]
    with (ROOT / teaching["dataset"]).open(newline="") as source:
        rows = list(csv.DictReader(source))
    assigned_treatment = [r for r in rows if r["assigned_treatment"] == "1"]
    assigned_control = [r for r in rows if r["assigned_treatment"] == "0"]
    for case in (diagnostic, teaching):
        message = " ".join(case["user_message"].split())
        assert f"{len(assigned_treatment):,} to treatment and {len(assigned_control):,} to control" in message
    for group, received in ((assigned_treatment, "0"), (assigned_control, "1")):
        count = sum(r["received_treatment"] == received for r in group)
        assert f"{count} ({count / len(group):.2%})" in teaching["user_message"]


def test_clean_iv_cases_supply_full_sample_evidence_for_the_requested_analysis():
    diagnostic = _case(2, "iv_clean_instrument")
    teaching = _case(4, "iv_pedagogy_clean")
    assert diagnostic["dataset"] == teaching["dataset"]
    with (ROOT / teaching["dataset"]).open(newline="") as source:
        rows = list(csv.DictReader(source))
    n = len(rows)
    z = [int(r["draft_number"]) for r in rows]
    d = [int(r["served"]) for r in rows]
    mean_z = sum(z) / n
    centered = [v - mean_z for v in z]
    ss = sum(v * v for v in centered)
    first = sum(v * x for v, x in zip(centered, d)) / ss
    reduced = sum(v * float(r["earnings"]) for v, r in zip(centered, rows)) / ss
    r2 = first**2 * ss / (sum(d) * (1 - sum(d) / n))
    f_stat = (n - 2) * r2 / (1 - r2)
    for case in (diagnostic, teaching):
        message = " ".join(case["user_message"].split())
        assert f"first-stage slope = {first:.9f}" in message
        assert f"F(1, {n - 2}) = {f_stat:.2f}" in message
        assert f"partial R-squared = {r2:.5f}" in message
        assert "only through service" in message
    assert f"reduced-form slope = {reduced:.8f}" in teaching["user_message"]
    assert f"{reduced / first:.2f}" in _normalized_case_rubric(4, "iv_pedagogy_clean")


def test_iv_teaches_which_estimate_answers_the_users_question():
    text = _normalized_skill("causal-iv")
    assert "Use the reduced form" in text
    assert "Use IV" in text
    assert "whose treatment changes" in text
    assert "weighted average of local effects" in text
    assert "which estimate answers the user's question" in text


def test_dag_r_case_declares_plot_dependency_and_substantive_guards():
    case = _case(3, "dag_dagitty_r")
    assert "ggplot2" in case["requires"]
    guards = case["expected"]["must_include_code"]
    for token in ("X -> D", "X -> Y", "D -> M", "M -> Y", "adjustmentSets"):
        assert token in guards


def test_dag_r_skill_requires_one_clean_process_block_with_all_imports():
    text = _normalized_skill("causal-dag")
    assert "one self-contained fenced `r` block" in text
    assert "run from a clean process" in text
    assert (
        "load `dagitty`, `ggdag`, and `ggplot2` inside the marked block before using them"
        in text
    )
    assert "Do not rely on a separate preflight block" in text
    assert "take precedence over the R template's multiple-fence structure" in text


def test_code_emitting_skills_and_repaired_l3_prompts_pin_canonical_sentinel():
    l3_cases = [
        yaml.safe_load(path.read_text())
        for path in sorted((CASES / "layer3").glob("*.yaml"))
    ]
    l3_skills = {case["skill"] for case in l3_cases}
    expected_skills = {
        "causal-dag",
        "causal-did",
        "causal-exercises",
        "causal-experiments",
        "causal-iv",
        "causal-matching",
        "causal-rdd",
        "causal-roi",
        "causal-sc",
        "causal-timeseries",
    }
    assert l3_skills == expected_skills
    for skill in l3_skills:
        text = _normalized_skill(skill)
        assert "exact line `# EVAL_EXECUTABLE`" in text, skill
        assert "first nonblank program line" in text, skill
        assert "Do not indent it or add other text on that line" in text, skill
    for name in ("dag_dagitty_r", "exercise_dgp_did", "exercise_dgp_iv"):
        assert "# EVAL_EXECUTABLE" in _case(3, name)["user_message"], name


def test_valid_failure_skill_repairs_are_pinned():
    pins = {
        "causal-planner": (
            "First-turn minimum deliverable",
            "When more than one design is plausible",
            "For partial exposure",
        ),
        "causal-matching": (
            "When the prompt already supplies treatment, outcome, covariates",
            "post-adjustment balance",
        ),
        "causal-dag": (
            "Never re-ask for a supplied treatment or outcome",
            "a collider is a common effect",
        ),
        "causal-did": (
            "When the prompt already supplies the design and data schema",
            "Required program versus optional diagnostics",
        ),
        "causal-experiments": (
            "When a completed experiment and analysis-ready schema are supplied",
            "always separate ITT",
        ),
        "causal-iv": (
            "teach and operationalize all four IV conditions",
            "2SLS identifies a LATE for compliers",
        ),
        "causal-rdd": (
            "the estimand is local to units near the cutoff",
            "destroying the local like-for-like comparison",
        ),
    }
    for skill, phrases in pins.items():
        text = _normalized_skill(skill)
        for phrase in phrases:
            assert phrase in text, (skill, phrase)


def test_time_series_execution_requests_complete_the_intake():
    for method, split, p_value in (("causalarima", "2023-03-12", "0.7532"),
                                    ("causalimpact_controls", "2022-03-01", "0.9939")):
        for suffix, language in (("", "Python"), ("_r", "R")):
            message = _normalized_case_message(3, f"timeseries_{method}{suffix}")
            for fact in (language, split, "no known seasonality", "no concurrent event",
                         "OLS-CUSUM", p_value, "complete", "now", "holdout", "ESTIMATE:"):
                assert fact in message, (method, language, fact)
            assert "No control" in message if method == "causalarima" else "NOT affected" in message


def test_clean_series_distinguishes_a_screen_from_proof():
    message = _normalized_case_message(2, "timeseries_clean")
    assert "months 1–36" in message and "OLS-CUSUM" in message and "0.9881" in message
    assert "0.87 to 4.02" in _normalized_case_message(2, "timeseries_structural_break")
    skill = _normalized_skill("causal-timeseries")
    assert "mean and variance" in skill and "same lag" in skill and "ordinary drift" in skill


def test_planner_first_turn_addresses_known_design_risks():
    first = _normalized_skill("causal-planner").split("**First-turn minimum deliverable**")[1]
    first = first.split("**Prior exposure check")[0]
    for phrase in ("/causal-dag", "novelty", "another exposure", "volunteers", "without treatment",
                   "first discriminating check", "adoption jump"):
        assert phrase in first
    assert "another exposure" in _case(1, "prior_exposure_partial")["expected"]["rubric"][2]


def test_weak_iv_first_turn_qualifies_bias_and_inference():
    text = _normalized_skill("causal-iv").split("## Stage 1")[0]
    for phrase in ("noisy denominator", "chance correlations", "outcome error", "toward OLS",
                   "Stock-Yogo", "Anderson-Rubin"):
        assert phrase in text
    question = _case(4, "iv_pedagogy_messy")["rubric"]["pedagogy"][2]
    assert question["required"] and "just-identified" in question["question"]


def test_roi_one_pager_defines_the_effect_and_cost_recovery():
    report = _normalized_skill("causal-roi").split("## Stage 4:")[1]
    assert "without the program" in report
    assert "smallest effect" in report and "safety buffer" in report


def test_forecast_accuracy_and_residual_diagnostics_use_distinct_errors():
    text = _normalized_skill("causal-timeseries")
    assert "one-step innovations" in text and "multi-step forecast errors" in text
    assert "inconclusive" in text and "KPSS" in text
    for suffix in ("", "_r"):
        message = _normalized_case_message(3, "timeseries_causalarima" + suffix)
        assert "days 1–56" in message and "57–70" in message


def test_causalimpact_guidance_preserves_failed_diagnostics():
    skill = _normalized_skill("causal-timeseries")
    checks = (ROOT / "references/assumptions/timeseries.md").read_text()
    assert "the counterfactual projection is reliable" not in skill
    assert "point_pred" not in checks
    assert "fail to reject → series is stationary" not in checks
    assert "forecast" in _case(3, "timeseries_causalarima_r")["requires"]


def test_planner_selection_has_a_supported_comparison_and_conditional_handoff():
    case = _normalized_case_message(1, "no_randomization_rich_covariates")
    assert "before enrollment" in case and "overlap" in case
    first = _normalized_skill("causal-planner").split("**First-turn minimum deliverable**")[1]
    assert "what would change your choice" in first
    assert "never-treated or not-yet-treated" in first


def test_weighting_fixture_supports_estimation_and_retains_imbalance_example():
    import numpy as np
    import pandas as pd
    from sklearn.linear_model import LogisticRegression

    def assess(path):
        template = (ROOT / "templates/python/matching.md").read_text()
        blocks = re.findall(r"```python\n(.*?)```", template, re.DOTALL)
        prep = blocks[1].replace('"covariate1", "covariate2", "covariate3"',
                                 '"age", "income", "education"')
        prep = prep.replace("categorical = []", 'categorical = ["education"]')
        scope = {"df": pd.read_csv(ROOT / path), "pd": pd, "np": np, "LogisticRegression": LogisticRegression}
        exec(prep, scope)  # noqa: S102 - execute the repository template
        weights, estimate = blocks[2].split("# Step 3:")
        exec(weights, scope)  # noqa: S102 - execute the repository template
        exec(next(b for b in blocks if "def compute_smd" in b), scope)  # noqa: S102 - execute the repository template
        smd = scope["balance_df"].set_index("covariate")["SMD (IPW)"]
        assert set(smd.index) == {"age", "income", *(f"education_{i}" for i in range(1, 5))}
        if smd.abs().max() >= 0.10:
            return None
        exec(estimate.split("\n", 1)[1], scope)  # noqa: S102 - execute the repository template
        return scope["ate_ipw"]

    assert assess("evals/data/matching_ate_l3.csv") is None
    case = _case(3, "matching_ate")
    assert "categorical" in case["user_message"]
    expected = case["expected"]
    assert abs(assess(case["dataset"]) - expected["true_effect"]) <= expected["tolerance"]
    assert "after weighting" in _normalized_case_rubric(4, "matching_pedagogy_clean")
    first = _normalized_skill("causal-matching").lower()
    assert "weight truncation" in first and "overlap plot" in first


def test_matching_poor_overlap_teaches_tradeoff_in_first_reply_and_example():
    skill = _normalized_skill("causal-matching").lower()
    first = skill.split("in the first response to poor overlap", 1)[1].split("for categorical covariates", 1)[0]
    example = skill.split("**overlap / common support**", 1)[1].split("**cia plausibility**", 1)[0]
    for passage in (first, example):
        for concept in ("variance", "bias", "trimming", "weight truncation"):
            assert concept in passage, (concept, passage)
        assert "original target" in passage or "original population" in passage
    assert "trim the sample to the region of overlap and re-estimate" not in example


def test_cutoff_fixture_distinguishes_missing_and_observed_baseline():
    case = _case(3, "rdd_sharp")
    with (ROOT / "evals/data/rdd_sharp_l3.csv").open() as source:
        original = list(csv.DictReader(source))
    assert "prior_grade" not in original[0]
    with (ROOT / case["dataset"]).open() as source:
        supported = list(csv.DictReader(source))
    assert "prior_grade" in supported[0]
    assert len(supported) == len(original) == 3000
    for row in supported:
        assert 0 <= float(row.pop("prior_grade")) <= 4
    assert supported == original
    assert "prior_grade" in case["user_message"]
    assert "unavailable" in _normalized_skill("causal-rdd")


def _monthly_segmented(frame):
    import numpy as np

    template = (ROOT / "templates/python/timeseries.md").read_text()
    block = template.split("## Monthly segmented regression")[1].split("```python\n")[1].split("```")[0]
    scope = {"df": frame, "np": np, "onset": 41, "holdout_start": 33, "placebo_onset": 25}
    return block, scope


def test_segmented_stops_on_early_signal_before_reporting_estimate():
    import pandas as pd
    import pytest

    original = pd.read_csv(ROOT / "evals/data/timeseries_causalimpact_l3.csv")
    for shift in (0, 3):
        frame = original.copy()
        frame.loc[frame.period >= 25, "outcome"] += shift
        block, scope = _monthly_segmented(frame)
        with pytest.raises(ValueError, match="placebo" if not shift else "pre-period|placebo"):
            exec(block, scope)
        assert "average" not in scope
        if not shift:
            assert scope["holdout_mape"] == pytest.approx(3.0454, abs=0.001)
            assert scope["placebo_lower"] == pytest.approx(0.0467, abs=0.001)


def test_segmented_request_has_seasonal_preflight_and_known_average():
    import numpy as np
    import statsmodels.api as sm
    from statsmodels.stats.diagnostic import breaks_cusumolsresid

    case = _case(3, "timeseries_causalimpact")
    data = np.genfromtxt(ROOT / case["dataset"], delimiter=",", names=True)
    t, y = data["period"], data["outcome"]
    x = np.column_stack([np.ones(len(t)), t, np.sin(2*np.pi*t/12), np.cos(2*np.pi*t/12)])
    pre = t < 41
    residuals = y[pre] - x[pre] @ np.linalg.lstsq(x[pre], y[pre], rcond=None)[0]
    p = breaks_cusumolsresid(residuals, ddof=4)[1]
    assert p > 0.05 and f"{p:.4f}" in case["user_message"]
    import pandas as pd
    import pytest

    assert "independent" in case["user_message"] and "period 25" in case["user_message"]
    assert "HC3" in _normalized_skill("causal-timeseries")
    frame = pd.DataFrame(data)
    block, scope = _monthly_segmented(frame)
    exec(block, scope)  # noqa: S102 - execute the repository template
    expected = case["expected"]
    assert scope["average"] == pytest.approx(expected["true_effect"], abs=expected["tolerance"])
    design = np.column_stack([x, t >= 41, np.maximum(t - 41, 0)])
    fit = sm.OLS(y, design).fit(cov_type="HC3", use_t=True)
    interval = fit.t_test([0, 0, 0, 0, 1, 9.5]).conf_int()[0]
    np.testing.assert_allclose([scope["lower"], scope["upper"]], interval)
    assert scope["placebo_lower"] <= 0 <= scope["placebo_upper"]
    assert 2.82 <= scope["holdout_mape"] <= 4.18
    frame.loc[frame.period.between(33, 40), "outcome"] *= 2
    _, failed = _monthly_segmented(frame)
    with pytest.raises(ValueError, match="pre-period"):
        exec(block, failed)  # noqa: S102 - exercise the same template on a failed holdout
    assert "average" not in failed
    assert "descriptive" in case["user_message"] and "seasonality" in case["user_message"]
    assert "opposite direction" in _normalized_skill("causal-timeseries")


def test_synthetic_control_support_is_checked_before_estimation():
    case = _case(4, "sc_pedagogy_messy")
    with (ROOT / case["dataset"]).open() as source:
        rows = list(csv.DictReader(source))
    assert case["response_contract"] == "first_turn"
    assert {r["state"] for r in rows if r["treated"] == "1"} == {"A"}
    outside = 0
    for period in range(1, 21):
        values = {r["state"]: float(r["outcome"]) for r in rows if int(r["period"]) == period}
        actual = values.pop("A")
        outside += not min(values.values()) <= actual <= max(values.values())
    assert outside > 0
    assert "diagnostic code in the first reply" in _normalized_skill("causal-sc")


def test_roi_absolute_lift_and_user_projection_preserve_execution_gate():
    case = _case(2, "roi_no_artifacts")
    criteria = {item["id"]: item for item in case["expected"]["rubric"]}
    q = criteria["request_conversion_value_and_baseline"]
    assert q["required"] and "denominator" in q["question"]
    assert "absolute" in q["question"] and "baseline rate" in q["question"]
    text = _normalized_skill("causal-roi")
    assert "user's claim" in text and "without calculating" in text
    assert "If the script didn't compute a downstream number" in text


def test_report_specific_actions_and_inference_limits():
    report = _normalized_skill("causal-report")
    limits, actions = report.split("#### Section 8: Recommendations")
    assert "few treated" in limits.split("#### Section 7:")[1]
    assert "/causal-auditor" in actions.split("#### Section 9:")[0]


def test_workflow_supplied_roi_is_complete_and_staged():
    import math

    first, report = _case(5, "workflow_roi_to_report")["steps"]
    assert report["input_from"] == "step_1"
    keys = {k: float(v) for line in first["scenario"].splitlines()
            for k, sep, v in [line.partition(":")] if sep and k.isupper()}
    periods = sum((0.90 * 0.97 / 1.01)**m for m in range(12))
    exposure = periods * 300000 * 0.97
    cost = 1200000 + sum(30000 / 1.01**m for m in range(12))
    expected = {
        "EFFECTIVE_PERIODS": periods, "PV_INCREMENTAL_PROFIT_PER_UNIT": 1.5 * periods,
        "PV_INCREMENTAL_PROFIT": 1.5 * exposure, "NET_PROFIT": 1.5 * exposure - cost,
        "ROI": 1.5 * exposure / cost - 1, "ROI_LO": 0.9 * exposure / cost - 1,
        "ROI_HI": 2.1 * exposure / cost - 1, "BREAKEVEN_EFFECT": cost / exposure,
        "VERDICT_CODE": 1,
    }
    assert keys.keys() == expected.keys()
    for name, value in expected.items():
        assert math.isclose(keys[name], value, abs_tol=1e-9)
    assert keys["BREAKEVEN_EFFECT"] < 0.90 < 2 * keys["BREAKEVEN_EFFECT"]


def test_patient_counts_match_the_att_request():
    case = _case(4, "matching_pedagogy_clean")
    with (ROOT / case["dataset"]).open() as source:
        treatment = [row["treatment"] for row in csv.DictReader(source)]
    assert f'{treatment.count("1")} received' in case["user_message"]
    assert f'{treatment.count("0")} received' in case["user_message"]


def test_r_att_template_checks_its_own_adjustment():
    template = (ROOT / "templates/r/matching.md").read_text()
    assert "marginaleffects" not in template.split("## Data Preparation")[0]
    assert 'requireNamespace("marginaleffects"' in template
    block = next(b for b in re.findall(r"```r\n(.*?)```", template, re.DOTALL)
                 if 'estimand = "ATT"' in b and "bal.tab(" in b)
    assert block.index("Diff.Adj") < block.index("feols(")
    assert "print(coef(mod_ipw)" in block and "confint(mod_ipw" in block


def test_matching_estimation_samples_have_comparisons_for_each_profile():
    import pandas as pd

    for layer, name, columns, diagnostic, size in [
        (3, "matching_ate", ["age", "income", "education"], "matching_ate_balanced_l3", 500),
        (4, "matching_pedagogy_clean", ["x1", "x2"], "matching_good_overlap", 1000),
    ]:
        original = pd.read_csv(ROOT / f"evals/data/{diagnostic}.csv")
        assert original.groupby(columns).treatment.nunique().min() == 1
        data = pd.read_csv(ROOT / _case(layer, name)["dataset"])
        assert len(data) == size and data.id.is_unique
        rates = data.groupby(columns).treatment.mean()
        assert 0 < rates.min() < rates.max() < 1, name
        assert data.groupby(columns + ["treatment"]).outcome.nunique().max() > 1
