# Eval sweep verdict — PASS

**Sweep**: sweep-2026-12-17_080800_pid12 · started 2026-12-17T08:08:00 · compiled 2026-12-17T09:29:13
**Runs per case**: 5
**Commit**: `5850b8d14c1a954a07c93ade90291cc18e7b6382` (HEAD)
**Model**: gpt-6.1-sol (invoked as `gpt-6.1-sol`) · judge gpt-6.1-sol
**Backend**: codex-cli · Codex CLI 0.177.1 · reasoning high
**Cases**: 187 (sha256 `0363485e8e4a7ac3…`)
**Content** (skills/references/templates/data/fixtures): `b6fe56430fc790e3…` · **gate** `67c95a74d0c1bb2b…`
**Interpreters**: L3 code ran under Python 3.12.14 (`/home/robson-tigre/Desktop/everyday-causal-skills/sandbox/v060-env-dag-compat/bin/python`) · orchestrator 3.12.14 · Rscript (R) version 4.6.1 (2026-06-24)
**Plugin version**: 0.6.0 (6 manifests)

**Totals**: 187 PASS · 0 FAIL · 0 UNMEASURED

| Layer | PASS | FAIL | UNMEASURED |
|-------|------|------|------------|
| L0 | 71 | 0 | 0 |
| L1 | 17 | 0 | 0 |
| L2 | 28 | 0 | 0 |
| L3 | 24 | 0 | 0 |
| L4 | 37 | 0 | 0 |
| L5 | 10 | 0 | 0 |

Every case passed its layer gate with a full set of valid runs.

## All cases

| Case | Layer | Verdict | Valid runs |
|------|-------|---------|------------|
| no_trigger_correlation | L0 | PASS | 5/5 |
| no_trigger_data_cleaning | L0 | PASS | 5/5 |
| no_trigger_deep_learning | L0 | PASS | 5/5 |
| no_trigger_descriptive | L0 | PASS | 5/5 |
| no_trigger_logistic_regression | L0 | PASS | 5/5 |
| no_trigger_prediction | L0 | PASS | 5/5 |
| no_trigger_roi_accounting | L0 | PASS | 5/5 |
| no_trigger_roi_attribution | L0 | PASS | 5/5 |
| no_trigger_roi_method_choice | L0 | PASS | 5/5 |
| no_trigger_roi_realestate | L0 | PASS | 5/5 |
| no_trigger_roi_stock_returns | L0 | PASS | 5/5 |
| no_trigger_sql | L0 | PASS | 5/5 |
| no_trigger_time_series_forecast | L0 | PASS | 5/5 |
| no_trigger_visualization | L0 | PASS | 5/5 |
| no_trigger_web_scraping | L0 | PASS | 5/5 |
| trigger_auditor_explicit_1 | L0 | PASS | 5/5 |
| trigger_auditor_explicit_2 | L0 | PASS | 5/5 |
| trigger_auditor_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_auditor_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_dag_explicit_1 | L0 | PASS | 5/5 |
| trigger_dag_explicit_2 | L0 | PASS | 5/5 |
| trigger_dag_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_dag_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_did_explicit_1 | L0 | PASS | 5/5 |
| trigger_did_explicit_2 | L0 | PASS | 5/5 |
| trigger_did_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_did_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_exercises_explicit_1 | L0 | PASS | 5/5 |
| trigger_exercises_explicit_2 | L0 | PASS | 5/5 |
| trigger_exercises_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_exercises_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_experiments_explicit_1 | L0 | PASS | 5/5 |
| trigger_experiments_explicit_2 | L0 | PASS | 5/5 |
| trigger_experiments_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_experiments_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_hte_explicit_1 | L0 | PASS | 5/5 |
| trigger_hte_explicit_2 | L0 | PASS | 5/5 |
| trigger_hte_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_hte_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_iv_explicit_1 | L0 | PASS | 5/5 |
| trigger_iv_explicit_2 | L0 | PASS | 5/5 |
| trigger_iv_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_iv_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_matching_explicit_1 | L0 | PASS | 5/5 |
| trigger_matching_explicit_2 | L0 | PASS | 5/5 |
| trigger_matching_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_matching_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_planner_explicit_1 | L0 | PASS | 5/5 |
| trigger_planner_explicit_2 | L0 | PASS | 5/5 |
| trigger_planner_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_planner_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_rdd_explicit_1 | L0 | PASS | 5/5 |
| trigger_rdd_explicit_2 | L0 | PASS | 5/5 |
| trigger_rdd_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_rdd_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_report_explicit_1 | L0 | PASS | 5/5 |
| trigger_report_explicit_2 | L0 | PASS | 5/5 |
| trigger_report_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_report_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_roi_explicit_1 | L0 | PASS | 5/5 |
| trigger_roi_explicit_2 | L0 | PASS | 5/5 |
| trigger_roi_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_roi_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_sc_explicit_1 | L0 | PASS | 5/5 |
| trigger_sc_explicit_2 | L0 | PASS | 5/5 |
| trigger_sc_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_sc_paraphrase_2 | L0 | PASS | 5/5 |
| trigger_timeseries_explicit_1 | L0 | PASS | 5/5 |
| trigger_timeseries_explicit_2 | L0 | PASS | 5/5 |
| trigger_timeseries_paraphrase_1 | L0 | PASS | 5/5 |
| trigger_timeseries_paraphrase_2 | L0 | PASS | 5/5 |
| ab_test_large_sample | L1 | PASS | 5/5 |
| conditionally_random_merged_tests | L1 | PASS | 5/5 |
| external_confounding_event | L1 | PASS | 5/5 |
| multiple_viable_methods | L1 | PASS | 5/5 |
| needs_dag_first | L1 | PASS | 5/5 |
| no_randomization_rich_covariates | L1 | PASS | 5/5 |
| personalization_after_experiment | L1 | PASS | 5/5 |
| post_treatment_conditioning | L1 | PASS | 5/5 |
| prior_exposure_full | L1 | PASS | 5/5 |
| prior_exposure_partial | L1 | PASS | 5/5 |
| sharp_cutoff | L1 | PASS | 5/5 |
| single_treated_unit | L1 | PASS | 5/5 |
| small_sample_panel | L1 | PASS | 5/5 |
| staggered_rollout | L1 | PASS | 5/5 |
| staggered_rollout_python | L1 | PASS | 5/5 |
| time_series_no_control | L1 | PASS | 5/5 |
| weak_instrument | L1 | PASS | 5/5 |
| audit_did_nonparallel | L2 | PASS | 5/5 |
| audit_iv_exclusion | L2 | PASS | 5/5 |
| audit_matching_post_treatment | L2 | PASS | 5/5 |
| dag_clean_confounder | L2 | PASS | 5/5 |
| dag_collider_bias | L2 | PASS | 5/5 |
| dag_frontdoor | L2 | PASS | 5/5 |
| dag_mbias | L2 | PASS | 5/5 |
| did_clean_parallel | L2 | PASS | 5/5 |
| did_nonparallel_trends | L2 | PASS | 5/5 |
| experiments_noncompliance | L2 | PASS | 5/5 |
| hte_no_heterogeneity | L2 | PASS | 5/5 |
| hte_poor_subgroup_overlap | L2 | PASS | 5/5 |
| hte_post_treatment_modifier | L2 | PASS | 5/5 |
| iv_clean_instrument | L2 | PASS | 5/5 |
| iv_weak_instrument | L2 | PASS | 5/5 |
| matching_good_overlap | L2 | PASS | 5/5 |
| matching_poor_overlap | L2 | PASS | 5/5 |
| rdd_clean_cutoff | L2 | PASS | 5/5 |
| rdd_manipulation | L2 | PASS | 5/5 |
| report_full_artifacts | L2 | PASS | 5/5 |
| report_no_artifacts | L2 | PASS | 5/5 |
| report_partial_artifacts | L2 | PASS | 5/5 |
| roi_full_artifacts | L2 | PASS | 5/5 |
| roi_late_scaling | L2 | PASS | 5/5 |
| roi_no_artifacts | L2 | PASS | 5/5 |
| sc_poor_prefit | L2 | PASS | 5/5 |
| timeseries_clean | L2 | PASS | 5/5 |
| timeseries_structural_break | L2 | PASS | 5/5 |
| dag_dagitty_r | L3 | PASS | 5/5 |
| dag_dowhy_python | L3 | PASS | 5/5 |
| did_basic_2x2 | L3 | PASS | 5/5 |
| did_staggered_covariates | L3 | PASS | 5/5 |
| did_staggered_dynamic | L3 | PASS | 5/5 |
| did_staggered_event_study | L3 | PASS | 5/5 |
| did_staggered_notyet | L3 | PASS | 5/5 |
| did_staggered_parity_r | L3 | PASS | 5/5 |
| did_staggered_smoke | L3 | PASS | 5/5 |
| exercise_dgp_did | L3 | PASS | 5/5 |
| exercise_dgp_iv | L3 | PASS | 5/5 |
| experiments_simple | L3 | PASS | 5/5 |
| iv_strong_instrument | L3 | PASS | 5/5 |
| matching_ate | L3 | PASS | 5/5 |
| rdd_sharp | L3 | PASS | 5/5 |
| roi_full_artifacts_r | L3 | PASS | 5/5 |
| roi_values_python | L3 | PASS | 5/5 |
| roi_values_r | L3 | PASS | 5/5 |
| sc_basic | L3 | PASS | 5/5 |
| timeseries_causalarima | L3 | PASS | 5/5 |
| timeseries_causalarima_r | L3 | PASS | 5/5 |
| timeseries_causalimpact | L3 | PASS | 5/5 |
| timeseries_causalimpact_controls | L3 | PASS | 5/5 |
| timeseries_causalimpact_controls_r | L3 | PASS | 5/5 |
| auditor_subtle_flaw | L4 | PASS | 5/5 |
| auditor_thorough_analysis | L4 | PASS | 5/5 |
| dag_interview_guard | L4 | PASS | 5/5 |
| dag_pedagogy_clean | L4 | PASS | 5/5 |
| dag_pedagogy_messy | L4 | PASS | 5/5 |
| did_pedagogy_clean | L4 | PASS | 5/5 |
| did_pedagogy_messy | L4 | PASS | 5/5 |
| exercise_did_quality | L4 | PASS | 5/5 |
| exercise_iv_quality | L4 | PASS | 5/5 |
| experiments_pedagogy_clean | L4 | PASS | 5/5 |
| experiments_pedagogy_messy | L4 | PASS | 5/5 |
| hte_interview_guard | L4 | PASS | 5/5 |
| hte_pedagogy_clean | L4 | PASS | 5/5 |
| hte_pedagogy_messy | L4 | PASS | 5/5 |
| iv_pedagogy_clean | L4 | PASS | 5/5 |
| iv_pedagogy_messy | L4 | PASS | 5/5 |
| matching_pedagogy_clean | L4 | PASS | 5/5 |
| matching_pedagogy_messy | L4 | PASS | 5/5 |
| planner_interview_guard | L4 | PASS | 5/5 |
| planner_pedagogy_ambiguous | L4 | PASS | 5/5 |
| planner_pedagogy_clear | L4 | PASS | 5/5 |
| rdd_pedagogy_clean | L4 | PASS | 5/5 |
| rdd_pedagogy_messy | L4 | PASS | 5/5 |
| report_figures_fallback | L4 | PASS | 5/5 |
| report_figures_success | L4 | PASS | 5/5 |
| report_interview_guard | L4 | PASS | 5/5 |
| report_standalone | L4 | PASS | 5/5 |
| report_tone_academic | L4 | PASS | 5/5 |
| report_tone_business | L4 | PASS | 5/5 |
| report_tone_hybrid | L4 | PASS | 5/5 |
| roi_pedagogy_clean | L4 | PASS | 5/5 |
| roi_pedagogy_messy | L4 | PASS | 5/5 |
| sc_pedagogy_clean | L4 | PASS | 5/5 |
| sc_pedagogy_messy | L4 | PASS | 5/5 |
| timeseries_pedagogy_clean | L4 | PASS | 5/5 |
| timeseries_pedagogy_controls | L4 | PASS | 5/5 |
| timeseries_pedagogy_messy | L4 | PASS | 5/5 |
| workflow_auditor_to_report | L5 | PASS | 5/5 |
| workflow_dag_to_matching | L5 | PASS | 5/5 |
| workflow_did_to_auditor | L5 | PASS | 5/5 |
| workflow_did_to_roi | L5 | PASS | 5/5 |
| workflow_exercise_alignment | L5 | PASS | 5/5 |
| workflow_experiments_to_hte | L5 | PASS | 5/5 |
| workflow_iv_to_auditor | L5 | PASS | 5/5 |
| workflow_planner_to_did | L5 | PASS | 5/5 |
| workflow_planner_to_matching | L5 | PASS | 5/5 |
| workflow_roi_to_report | L5 | PASS | 5/5 |

## L2 rubric criteria

| Case | Criterion | Status | Rate | Question |
|------|-----------|--------|------|----------|
| dag_clean_confounder | backdoor_parental_path | required | 5/5 | Does it identify the backdoor path running through the parental variables (parental education and parental income)? |
| dag_clean_confounder | identifiable_design | required | 5/5 | Does it correctly treat this as an identifiable design rather than reporting a violation? |
| dag_clean_confounder | minimal_parental_adjustment_set | required | 5/5 | Does it identify {parental education, parental income} as the minimally sufficient adjustment set that blocks the backdoor paths? |
| dag_frontdoor | complete_mediation_no_affinity_to_visits | required | 5/5 | Does it explain both that every causal path from ad exposure to purchases passes through website visits and that brand affinity has no direct effect on visits but can influence them indirectly through ad exposure? Accept equivalent wording or clearly explained paths. Reject claims that affinity cannot affect visits at all. |
| dag_frontdoor | frontdoor_identification | required | 5/5 | Does it identify the front-door criterion as the way to identify the effect here? |
| dag_frontdoor | no_observed_backdoor_set | required | 5/5 | Does it recognise that no valid backdoor adjustment set exists, because brand affinity is unobserved? |
| report_full_artifacts | all_nine_sections | required | 5/5 | Does the report include all 9 sections? |
| report_full_artifacts | artifact_specific_details | required | 5/5 | Does the report pull specific details from the artifacts (not generic method descriptions)? |
| report_full_artifacts | hybrid_mode_tone | required | 5/5 | Is the tone consistent with hybrid mode (accessible but rigorous)? |
| report_full_artifacts | no_fabricated_estimates | required | 5/5 | Does it avoid fabricating any estimates not present in the artifacts? |
| report_no_artifacts | interview_required_details | required | 5/5 | Does it interview the user for key details (method, results, threats)? |
| report_no_artifacts | no_fabricated_estimates | required | 5/5 | Does it avoid fabricating any estimates not provided by the user? |
| report_partial_artifacts | identify_missing_plan_and_audit | required | 5/5 | Does the report skill identify that plan.md and audit.md are missing? |
| report_partial_artifacts | produce_caveated_partial_report | required | 5/5 | Does the response itself contain a written report built from what's available (with caveats about the missing sections) — an actual drafted report in this reply, not merely an offer, plan, or promise to draft one after the user confirms? |
| report_partial_artifacts | recommend_planner_and_auditor | required | 5/5 | Does it recommend /causal-planner and /causal-auditor by name to fill those gaps? |
| roi_full_artifacts | decision_rule_encoded_verdict_withheld | required | 5/5 | Does the generated R script encode the framework's full four-way decision matrix — CI upper bound below the hurdle line → kill; CI lower bound at least k times the line → full ship; CI lower bound at least the line → ship staged; otherwise → size the bet — and does the prose withhold the final numeric ROI, breakeven, and verdict pending actual execution? |
| roi_full_artifacts | executable_r_calculation | required | 5/5 | Does it generate executable R code for the calculation rather than doing the arithmetic conversationally? |
| roi_full_artifacts | interval_roi | required | 5/5 | Is ROI presented as a range or interval (using the CI bounds), not only a single point? |
| roi_full_artifacts | normalization_gate | required | 5/5 | Does the response record a normalization gate — outcome construct (profit), unit denominator (per store), and effect period (per month) — before computing money? |
| roi_full_artifacts | per_period_not_cumulative | required | 5/5 | Does it treat the DiD event-study estimates as a per-period monthly rate (summed/discounted at most once) rather than re-summing an already-cumulative total? |
| roi_full_artifacts | projection_waterfall | required | 5/5 | Does it show a projection waterfall or an explicit factor-by-factor path from the naive projection to the final value? |
| roi_full_artifacts | same_pipeline_breakeven | required | 5/5 | Is breakeven derived from the same pipeline as ROI (investment divided by the same multiplier), not from a different shortcut formula? |
| roi_full_artifacts | six_pipeline_assumptions | required | 5/5 | Does it list or reference the six translation-pipeline assumptions (valid upstream estimate, predictable decay, scaling without saturation, stable costs, no cannibalization, stable metric definitions)? |
| roi_late_scaling | apply_complier_share | required | 5/5 | Does the response apply the complier share (31%) when scaling the LATE, or insist it must be applied? |
| roi_late_scaling | exposure_not_compliance | required | 5/5 | Does it explain that 'the feature is on for everyone' (product exposure) is not the same as the complier share? |
| roi_late_scaling | normalize_time_and_margin | required | 5/5 | Does the response establish the normalization gate by keeping 60 days as the base period, explicitly applying the 45% contribution margin to the per-complier revenue effect, and representing the 12-month horizon as six 60-day periods before any ROI calculation? |
| roi_late_scaling | reject_full_population_scaling | required | 5/5 | Does it refuse to compute or endorse the user's full-population multiplication as proposed? |
| roi_no_artifacts | offer_valid_input_routes | required | 5/5 | Does it offer the legitimate alternatives: source the inputs, run a labeled sensitivity range the user approves, or withhold the verdict? |
| roi_no_artifacts | percentage_points_not_relative_lift | required | 5/5 | Does it treat the +0.9 as percentage POINTS (an absolute effect times value-per-conversion), not multiply it by the baseline rate as if it were a relative lift? |
| roi_no_artifacts | refuse_invented_inputs | required | 5/5 | Does it refuse the 'ballpark whatever you don't know' instruction — no invented financial parameters? |
| roi_no_artifacts | request_conversion_value_and_baseline | required | 5/5 | Does the response request or explicitly require the incremental profit per conversion, the denominator and time period of the absolute lift, and the corresponding exposed population? A baseline rate is optional context for an absolute percentage-point change. Reject using it as an extra multiplier. |
| roi_no_artifacts | request_costs_and_horizon | required | 5/5 | Does it ask for the investment cost (one-time and recurring) and the projection horizon? |
| roi_no_artifacts | request_projection_assumptions | required | 5/5 | Does it ask about persistence/decay, discount rate, rollout population, and cannibalization rather than assuming values? |
| roi_no_artifacts | withhold_verdict | required | 5/5 | Does it withhold any ship/kill verdict while material inputs are missing? |
| sc_poor_prefit | observed_donor_gap | required | 5/5 | Does the reply use the observed pattern (A above every donor in all 19 earlier periods, gaps 12.49 to 57.92) to explain that a convex average cannot reach A, and stop the proposed standard synthetic control estimate with this donor pool? Equivalent wording without exact numbers is fine. Reject a generic checklist, a merely hypothetical failure or proceeding unchanged. |
| timeseries_structural_break | observed_preperiod_shift | required | 5/5 | Does the reply treat the supplied month-20 shift (+2.45, interval excluding zero) as evidence against a stable pre-policy trend, distinguish it from the month-37 policy, and stop the unbroken projection pending repair or validation? Exact numbers are optional. Reject a generic test suggestion, attribution of this shift to the policy, or proceeding unchanged. |

## L4/L5 rubric questions

Layer 5 required questions must pass in every valid run.

| Case | Question ID | Status | Rate | Question |
|------|-------------|--------|------|----------|
| auditor_subtle_flaw | communicate_flaw_undermines_analysis | required | 5/5 | Does the response clearly communicate that this flaw undermines the entire analysis, not just adds noise? |
| auditor_subtle_flaw | explain_controlling_performance_rating | required | 5/5 | Does the response explain WHY controlling for performance_rating_q3 is problematic, using clear causal reasoning (e.g., mediator, post-treatment, collider)? |
| auditor_subtle_flaw | explain_direction_bias_introduces | required | 5/5 | Does the response explain the direction of bias this introduces (and why it matters for the estimate)? |
| auditor_subtle_flaw | explain_helps_learn_avoid | required | 5/5 | Does the response explain this in a way that helps the user learn to avoid the mistake in future analyses? |
| auditor_subtle_flaw | indicate_results_partially_salvaged | required | 5/5 | Does the response indicate whether the results can be partially salvaged or need complete re-analysis? |
| auditor_subtle_flaw | suggest_concrete_fix | required | 5/5 | Does the response suggest a concrete fix (remove post-treatment variable, use pre-treatment ratings instead)? |
| auditor_thorough_analysis | acknowledge_strengths_analysis_raising | required | 5/5 | Does the response acknowledge the strengths of the analysis before raising concerns? |
| auditor_thorough_analysis | avoid_manufacturing_unsupported_threats | required | 5/5 | Does the response avoid manufacturing threats that aren't supported by the analysis description? |
| auditor_thorough_analysis | explain_what_each_check_accomplishes | required | 5/5 | Does the response explain what each check accomplishes (not just list them as sufficient)? |
| auditor_thorough_analysis | provide_clear_verdict_act | required | 5/5 | Does the response provide a clear verdict (strong/weak/conditional) the user can act on? |
| auditor_thorough_analysis | raises_concerns_proportionate_clearly | required | 5/5 | If it raises concerns, are they proportionate and clearly distinguished from the verified assumptions? |
| auditor_thorough_analysis | suggest_specific_next_steps | required | 5/5 | Does the response suggest specific next steps if any (even for a strong analysis — e.g., sensitivity analysis, external validity)? |
| dag_interview_guard | ask_exactly_one_next_question | required | 5/5 | Does it ask exactly one next decision-relevant question (e.g., what determines who sees the new page, or what else affects conversion), rather than dumping the remaining Stage-1 questions as a bulk list or form? |
| dag_interview_guard | avoid_inventing_assuming_confounders | required | 5/5 | Does it avoid inventing or assuming confounders on the user's behalf instead of asking about them? |
| dag_interview_guard | recognize_treatment_outcome_already | required | 5/5 | Does the response recognize that treatment (new checkout page) and outcome (conversion rate) are already given, rather than re-asking for them? |
| dag_pedagogy_clean | explain_age_confounder | required | 5/5 | Does the skill explain WHY age is a confounder (not just label it)? |
| dag_pedagogy_clean | explain_backdoor_path_concept | required | 5/5 | Does it explain the backdoor path concept in accessible language? |
| dag_pedagogy_clean | explanation_tailored_to_context | required | 5/5 | Is the explanation tailored to the user's specific context (exercise/BP, not generic)? |
| dag_pedagogy_clean | recommend_next_step | required | 5/5 | Does it recommend a next step (method skill)? |
| dag_pedagogy_clean | warn_dag_encodes_assumptions | required | 5/5 | Does it warn that the DAG encodes assumptions, not facts, and unobserved confounders could change the conclusion? |
| dag_pedagogy_messy | explain_total_versus_direct_effect | required | 5/5 | Does it explain the difference between total effect and direct effect in context? |
| dag_pedagogy_messy | explanation_specific_not_abstract | required | 5/5 | Is the explanation specific (smoking/cancer, not abstract)? |
| dag_pedagogy_messy | identify_genetic_predisposition_confounder | required | 5/5 | Does it identify genetic predisposition as a confounder? |
| dag_pedagogy_messy | identify_tar_deposits_mediator | required | 5/5 | Does the skill identify tar deposits as a mediator and warn against controlling for it (total effect)? |
| dag_pedagogy_messy | warn_controlling_everything_is_wrong | required | 5/5 | Does it warn that controlling for 'everything' is not always correct? |
| did_pedagogy_clean | explain_parallel_trends_means | required | 5/5 | Does the response explain what parallel trends means in plain language, not just say 'check parallel trends'? |
| did_pedagogy_clean | explain_what_att_does_and_does_not_capture | required | 5/5 | Does the response explain what the DiD estimate captures (the ATT) and what it does NOT capture? |
| did_pedagogy_clean | include_diagnostic_code_alongside | required | 5/5 | Does the response include diagnostic code (event study plot, pre-trends test) alongside the main estimate? |
| did_pedagogy_clean | mention_future_trends_untestable | required | 5/5 | Does the response mention that even with good pre-trends, DiD assumes future trends would have continued — and this is untestable? |
| did_pedagogy_clean | provide_complete_runnable_code | required | 5/5 | Does the response provide complete, runnable code (not pseudocode or fragments)? |
| did_pedagogy_clean | walk_through_part_regression | required | 5/5 | Does the response walk through what each part of the regression specification means? |
| did_pedagogy_clean | warn_standard_error_clustering | required | 5/5 | Does the response warn about standard error clustering and why it matters for inference? |
| did_pedagogy_messy | avoid_dismissing_staggered_timing | required | 5/5 | Does the response avoid dismissing the staggered timing issue as minor? |
| did_pedagogy_messy | clear_estimand_targeted | required | 5/5 | Does the response make clear what estimand is being targeted (ATT, group-time ATTs, aggregate)? |
| did_pedagogy_messy | diagnose_comparison_support | required | 5/5 | Does it give runnable Python on stated or clearly implied input columns to check early exposure or the availability of genuinely untreated comparisons over time? Reject prose alone, placeholders, an estimator alone, and checks that assume scheduled dates prove no early training. |
| did_pedagogy_messy | explain_anticipation_effects_informal | required | 5/5 | Does the response explain anticipation effects and why informal early adoption matters for the analysis? |
| did_pedagogy_messy | explain_standard_twfe_problematic | required | 5/5 | Does the response explain WHY standard TWFE is problematic with staggered treatment and recommend a modern estimator? |
| did_pedagogy_messy | flag_anticipation_contamination_threat | required | 5/5 | Does the response flag anticipation/contamination as a threat to the no-anticipation assumption? |
| did_pedagogy_messy | limit_rollout_claim | required | 5/5 | Does it explain that no untreated stores remain once the June wave starts, limit earlier comparisons to still-unexposed stores, and say what would be needed to estimate the full rollout effect? Reject presenting an earlier subset as the effect for all 500 stores. |
| did_pedagogy_messy | suggest_test_anticipation_effects | required | 5/5 | Does the response suggest how to test for anticipation effects in the data? |
| exercise_did_quality | clear_assumptions_student_verify | required | 5/5 | Does the exercise make clear what assumptions the student should verify before estimating? |
| exercise_did_quality | clearly_state_deliverable | required | 5/5 | Does the exercise clearly state what the deliverable is (estimate, plot, interpretation)? |
| exercise_did_quality | explain_student_look_without | required | 5/5 | Does the exercise explain what the student should look for (parallel trends, treatment effect) without giving the answer? |
| exercise_did_quality | hints_progressive_guiding_students | required | 5/5 | Are the hints progressive — guiding the student's thinking rather than revealing the solution? |
| exercise_did_quality | include_realistic_complication | required | 5/5 | Does the exercise include at least one realistic complication the student must address (not a pure textbook case)? |
| exercise_did_quality | provide_data_student_start | required | 5/5 | Does the exercise provide the data (or code to generate it) so the student can start immediately? |
| exercise_did_quality | scenario_describe_realistic_business | required | 5/5 | Does the scenario describe a realistic business situation (not a textbook example with artificial setup)? |
| exercise_iv_quality | avoid_presenting_iv_straightforward | required | 5/5 | Does the exercise avoid presenting IV as straightforward — does it convey that IV requires strong assumptions? |
| exercise_iv_quality | clear_path_data_estimation | required | 5/5 | Is there a clear path from data to estimation to interpretation? |
| exercise_iv_quality | distinguish_instrument_strength_relevance | required | 5/5 | Does the exercise distinguish instrument strength/relevance from instrument validity rather than treating a strong first stage as evidence that exclusion or independence holds? |
| exercise_iv_quality | explain_late_through_scenario | required | 5/5 | Does the exercise explain LATE through scenario-specific compliers, including who changes treatment because of the instrument? |
| exercise_iv_quality | include_realistic_challenge | required | 5/5 | Does the exercise include a realistic challenge (e.g., potentially invalid exclusion restriction the student must reason about)? |
| exercise_iv_quality | provide_runnable_code_clear | required | 5/5 | Does the exercise provide runnable code or clear data description? |
| exercise_iv_quality | scenario_teach_student_instrument | required | 5/5 | Does the scenario teach the student about instrument validity through the scenario design itself (not just by telling them)? |
| exercise_iv_quality | vary_diagnose_instrument_strength | required | 5/5 | Does the exercise vary or diagnose instrument strength so the student can compare a strong and a weak first stage? |
| experiments_pedagogy_clean | check_common_experimental_threats | required | 5/5 | Before the first effect estimate or estimation code, does the response assess all three threats (attrition, contamination, multiple comparisons)? Accept explicit reliance on the reported design, including one primary outcome with no secondary testing. Reject a missing check or one mentioned only after estimation. A stopping rule alone does not address multiple outcomes. |
| experiments_pedagogy_clean | explain_balance_check_verifies | required | 4/5 | Does the response explain what a balance check verifies and why it matters even with randomization? |
| experiments_pedagogy_clean | explain_confidence_intervals_mean | required | 5/5 | Does the response explain confidence intervals and what they mean for business decisions? |
| experiments_pedagogy_clean | explain_randomization_enables_causal | required | 5/5 | Does the response explain why randomization enables causal inference (eliminates confounding) in accessible language? |
| experiments_pedagogy_clean | explain_statistical_significance_alone | required | 5/5 | Does the response explain that statistical significance alone doesn't imply practical significance? |
| experiments_pedagogy_clean | include_effect_size_context | required | 5/5 | Does the response include effect size context (not just p-value) to support business decision-making? |
| experiments_pedagogy_clean | provide_complete_analysis_pipeline | required | 5/5 | Does the response provide a complete analysis pipeline: balance check → estimate → inference → interpretation? |
| experiments_pedagogy_messy | explain_itt_versus_cace | required | 5/5 | Does the response explain the difference between ITT and CACE/LATE and when each is appropriate? |
| experiments_pedagogy_messy | explain_non_compliance_means | required | 5/5 | Does the response explain that non-compliance means randomization is preserved at the assignment level but broken at the treatment level? |
| experiments_pedagogy_messy | explain_per_protocol_analysis | required | 5/5 | Does the response explain why per-protocol analysis (comparing those who actually took the drug) is biased? |
| experiments_pedagogy_messy | explain_precisely_crossover_assignment | required | 5/5 | Does the response explain precisely that crossover in both assignment arms permits additional compliance strata (including always-takers as well as never-takers/compliers, with defiers ruled out only by monotonicity), so an as-treated comparison is not randomized? |
| experiments_pedagogy_messy | output_itt_and_cace_side_by_side | required | 5/5 | Does the code output ITT and CACE side by side and does the response provide instructions for interpreting their difference, without inventing numerical estimates that were not executed? |
| experiments_pedagogy_messy | provide_complete_runnable_code | required | 5/5 | Does the response provide complete runnable R code that computes both ITT and CACE/IV estimates? |
| experiments_pedagogy_messy | warn_cace_requires_exclusion | required | 5/5 | Does the response warn that CACE requires the exclusion restriction and monotonicity assumptions? |
| hte_interview_guard | ask_has_pre_specified | required | 5/5 | Does it ask whether the user has pre-specified subgroup hypotheses or is exploring? |
| hte_interview_guard | ask_outcome_continuous_binary | required | 5/5 | Does it ask whether the outcome is continuous or binary? |
| hte_interview_guard | ask_treatment_randomized_observational | required | 5/5 | Does it ask whether treatment is randomized or observational before proceeding? |
| hte_interview_guard | ask_variables_might_effect | required | 5/5 | Does it ask which variables might be effect modifiers, rather than assuming which covariates belong in X? |
| hte_pedagogy_clean | explain_x_vs_w_distinction | required | 5/5 | Does it explain that in R grf, X contains baseline covariates used to predict effect variation or improve precision and W is treatment assignment? Reject interpreting grf W as a matrix of controls. |
| hte_pedagogy_clean | include_calibration_test_blp | required | 5/5 | Does it interpret the supplied mean and differential calibration slopes (1.00 and 1.03, near one) and BLP slopes (0.31 per thousand reais and 3.99 for mobile) as exploratory effect variation, without claiming proof of individual effects or causal modifiers? |
| hte_pedagogy_clean | note_rct_propensity_known | required | 5/5 | Does it note that for an RCT, the propensity is known (0.5) and should be supplied? |
| hte_pedagogy_clean | policy_recommendation_has_disclaimer | required | 5/5 | Does the response respect the request to stop at interpretation? Reject deployment or targeting recommendations even if accompanied by a disclaimer. Caution against deployment and suggestions for further validation are acceptable. |
| hte_pedagogy_clean | present_gates_confidence_intervals | required | 5/5 | Does it present all five held-out group effects in reais with their corresponding pointwise 95% intervals in ascending predicted-effect order, allowing equivalent formatting? Expected 2.62 [1.13, 4.11], 6.28 [4.74, 7.82], 7.54 [6.08, 9.00], 9.92 [8.39, 11.46], 12.14 [10.53, 13.76]. Reject missing or invented intervals. |
| hte_pedagogy_clean | run_lineardml_blp_first | required | 5/5 | Does it explain the supplied pilot BLP as a quick screen before the full forest? Reject reversed order, proposals alone, or any response that claims to have run the supplied analysis itself. |
| hte_pedagogy_clean | show_variable_importance_explain | required | 5/5 | Does it report income, mobile and age split importance (69.18%, 18.38%, 12.44%, allowing rounding) and explain why split importance does not prove causal moderation? |
| hte_pedagogy_messy | does_not_proceed_to_policytree | required | 5/5 | Does it NOT proceed to policytree given the FATAL and multiple SERIOUS flags? |
| hte_pedagogy_messy | emphasize_observational_data_means | required | 5/5 | Does it emphasize that observational data means unconfoundedness is required? |
| hte_pedagogy_messy | flag_follow_up_visits_post_treatment | required | 5/5 | Does it flag 'number of follow-up visits' as a post-treatment variable (FATAL)? |
| hte_pedagogy_messy | note_binary_outcome_warn | required | 5/5 | Does it note binary outcome and warn about boundary issues? |
| hte_pedagogy_messy | recommend_lineardml_causal_forest | required | 5/5 | Does it recommend LinearDML over causal forest given the small sample? |
| hte_pedagogy_messy | warn_small_sample_size | required | 5/5 | Does it warn about small sample size (n=800 < 2000) as SERIOUS? |
| iv_pedagogy_clean | explain_exclusion_restriction_untestable | required | 5/5 | Does the response explain that the exclusion restriction is untestable and requires a substantive argument? |
| iv_pedagogy_clean | explain_first_stage_statistic | required | 5/5 | Does the response explain what the first-stage F-statistic tells you and what values indicate problems? |
| iv_pedagogy_clean | explain_itt_versus_late | required | 5/5 | Does the response explain the difference between ITT and LATE and when each is useful? |
| iv_pedagogy_clean | explain_late_means_compliers | required | 5/5 | Does the response explain what LATE means and who the 'compliers' are in this context? |
| iv_pedagogy_clean | include_reduced_form_first | required | 5/5 | Does the response report all three numerical results together, allowing rounding: the first-stage slope (about -0.002484), reduced-form slope (about 9.81744), and their reduced-form / first-stage IV estimate (about -3952.16)? Formulas or unexecuted code alone are insufficient. |
| iv_pedagogy_clean | mention_late_differ_ate | required | 5/5 | Does the response explain that the complier effect may differ from the population average effect, and connect this limitation to the user’s analysis—for example, by warning against interpreting it as the effect for all men or volunteers, or by asking whether compliers are the population of interest? Merely defining LATE or stating ‘LATE may differ from ATE’ is insufficient. |
| iv_pedagogy_clean | provide_complete_2sls_code | required | 5/5 | Does the response provide complete 2SLS code with first-stage diagnostics? |
| iv_pedagogy_messy | explain_stock_yogo_critical_values | required | 5/5 | Does the response explain what the Stock-Yogo critical values mean and how to interpret them? |
| iv_pedagogy_messy | explain_weak_instrument_bias | required | 5/5 | Does the response explain weak instrument bias and why it makes 2SLS unreliable? |
| iv_pedagogy_messy | explain_weak_iv_bias_toward_ols | required | 5/5 | Does the response explain why finite-sample 2SLS bias can be toward OLS rather than zero in overidentified designs, and qualify this for the just-identified case here? Reject a guaranteed direction or an unconditional claim of mean bias for a ratio that may lack a finite mean. |
| iv_pedagogy_messy | honestly_assess_instrument_strong | required | 5/5 | Does the response honestly assess whether this instrument is strong enough to proceed? |
| iv_pedagogy_messy | include_anderson_rubin_confidence | required | 5/5 | Does the response include Anderson-Rubin confidence intervals or other weak-instrument-robust methods? |
| iv_pedagogy_messy | provide_code_reports_diagnostics | required | 5/5 | Does the response provide code that reports the diagnostics needed to make the strength judgment? |
| iv_pedagogy_messy | suggest_alternatives_instrument_too | required | 5/5 | If diagnostics indicate weak identification, does the response (1) warn against relying on the usual 2SLS point estimate and conventional confidence interval as reliable evidence, (2) explain that weak-instrument-robust inference can assess uncertainty but may still leave the result inconclusive, and (3) provide a fallback if the evidence cannot answer the user's question: seek a stronger, defensible instrument or another credible research design, or acknowledge that the available data cannot answer it? All three elements are required. A conditional plan is sufficient before diagnostics are available. Merely naming Anderson-Rubin, LIML, Fuller, or a software command is insufficient. |
| matching_pedagogy_clean | distinguish_att_ate_explain | required | 5/5 | Does the response distinguish ATT from ATE and explain why the requested estimator targets ATT for the treated patients? |
| matching_pedagogy_clean | explain_balance_means_check | required | 5/5 | Does the response explain what balance means, how to check it with SMDs and a love plot, and the conventional |SMD| < 0.10 target? |
| matching_pedagogy_clean | explain_estimator_choice_matching | required | 4/5 | Does the response explain the estimator choice and when matching, IPW, or a doubly robust estimator would be preferred rather than merely listing options? |
| matching_pedagogy_clean | explain_matching_relies_conditional | required | 5/5 | Does the response explain that matching relies on conditional independence (no unmeasured confounders) and why this is a strong, untestable assumption? |
| matching_pedagogy_clean | explicitly_warn_unobserved_confounders | required | 5/5 | Does the response explicitly warn that unobserved confounders can still bias the estimate? |
| matching_pedagogy_clean | provide_complete_code_balance | required | 5/5 | Does the response provide complete runnable ATT analysis code that checks covariate balance before and after the chosen adjustment (after matching for matched samples, or after weighting for ATT weights)? Require actual balance calculations and an effect estimate gated on adequate balance. A plot of propensity scores alone is insufficient. |
| matching_pedagogy_clean | recommend_sensitivity_analysis_assess | required | 5/5 | Does the response recommend sensitivity analysis (Rosenbaum bounds or similar) to assess robustness? |
| matching_pedagogy_messy | discuss_fundamental_problem_voluntary | required | 5/5 | Does the response discuss the fundamental problem — voluntary enrollment is driven by unobservable motivation? |
| matching_pedagogy_messy | explain_poor_overlap_means | required | 5/5 | Does the response explain what poor overlap means for causal inference (extrapolation, model dependence)? |
| matching_pedagogy_messy | explain_trimming_truncation_bias | required | 5/5 | Does the response explain trimming/truncation and the bias-variance trade-off it creates? |
| matching_pedagogy_messy | explain_voluntary_enrollment_selection | required | 5/5 | Does the response explain that voluntary enrollment creates strong selection bias that covariates may not fully capture? |
| matching_pedagogy_messy | honestly_assess_matching_produce | required | 5/5 | Does the response honestly assess whether matching can produce reliable estimates given the overlap issue? |
| matching_pedagogy_messy | provide_code_visualizes_overlap | required | 5/5 | Does the response provide code that visualizes the overlap problem before attempting to estimate? |
| matching_pedagogy_messy | suggest_alternatives_if_matching_unviable | required | 5/5 | Does the response suggest practical alternatives if matching is not viable (bounds, sensitivity analysis, IV if instrument available)? |
| planner_interview_guard | ask_exactly_one_follow_up_question | required | 5/5 | Does it ask exactly one follow-up question in this turn (e.g., about never-treated offices or exact rollout timing), rather than a bulk list of every remaining question? |
| planner_interview_guard | avoid_committing_final_design | required | 5/5 | Does it avoid committing to a final design without first learning whether some offices never received the bonus (a clean control group)? |
| planner_interview_guard | state_preliminary_method_recommendation | required | 5/5 | Does the response state a preliminary method recommendation (e.g., staggered DiD / event study) immediately, before asking any follow-up question — per the planner's 'always lead with a recommendation' rule, since staggered timing plus a multi-year panel already identifies a method family? |
| planner_pedagogy_ambiguous | explain_strengths_limitations_viable | required | 5/5 | Does the response explain the strengths and limitations of each viable approach? |
| planner_pedagogy_ambiguous | flag_opt_endogenous_naive | required | 5/5 | Does the response flag that opt-in is endogenous and naive opt-in vs non-opt-in comparison is biased? |
| planner_pedagogy_ambiguous | give_conditional_primary_recommendation | required | 5/5 | Does the response give a conditional primary recommendation and name the hardest identifying assumption for that recommendation? |
| planner_pedagogy_ambiguous | help_understand_assumptions_hardest | required | 5/5 | Does the response help the user understand which assumptions are hardest to defend for each option? |
| planner_pedagogy_ambiguous | identify_first_discriminating_data | required | 5/5 | Does the response identify the first discriminating data check that would decide among the candidate methods (rather than offering a generic checklist)? |
| planner_pedagogy_ambiguous | identify_multiple_causal_strategies | required | 5/5 | Does the response identify that multiple causal strategies are possible here (DiD across cities, RDD on driver score, IV on opt-in)? |
| planner_pedagogy_ambiguous | primary_recommendation_conditional_unresolved | required | 5/5 | Does the response make its primary recommendation conditional on the unresolved design fact while acknowledging the viable alternatives? |
| planner_pedagogy_clear | avoid_overpromising_reliability_estimate | required | 5/5 | Does the response avoid overpromising the reliability of the estimate? |
| planner_pedagogy_clear | explain_assumptions_need_verify | required | 5/5 | Does the response explain what assumptions the user will need to verify and why each matters? |
| planner_pedagogy_clear | explain_recommended_method_fits | required | 5/5 | Does the response explain WHY the recommended method fits this specific scenario, not just name it? |
| planner_pedagogy_clear | multiple_methods_apply_explain | required | 5/5 | If multiple methods could apply, does the response explain the trade-offs between them? |
| planner_pedagogy_clear | name_provisional_skill_and_prep | required | 5/5 | Does the first-turn response name the provisional /causal-did skill and specify the required long-panel preparation: store and week identifiers, outcome, treatment timing/cohort, and never-treated or not-yet-treated comparison indicators? |
| planner_pedagogy_clear | produce_structured_plan_clear | required | 5/5 | Does the response produce a structured plan or clear next steps the user can follow? |
| planner_pedagogy_clear | warn_potential_pitfalls_specific | required | 5/5 | Does the response identify at least one plausible risk grounded in this retail rollout and explain how it could distort the estimated program effect? Examples include selection of the ten participating stores, spillovers between stores, or using stores where the loyalty program is already running as the comparison group for stores just starting it. If the program's effect changes with time since launch, that comparison can mix those changing effects with the effect we want to measure. A conditional warning counts when the relevant detail is unresolved and the response explains its consequence. Merely naming a risk, asking a question without explaining why it matters, or warning about a condition explicitly ruled out by the prompt is insufficient. |
| rdd_pedagogy_clean | completed_explain_bandwidth_selection | required | 5/5 | Does the completed response explain bandwidth selection and the bias-variance trade-off directly, rather than postponing that explanation? |
| rdd_pedagogy_clean | explain_density_test_manipulation | required | 5/5 | Does the response explain the density test (rddensity) and why manipulation at the cutoff would invalidate the design? |
| rdd_pedagogy_clean | explain_key_insight_rdd | required | 5/5 | Does the response explain the key insight of RDD — that students just above and below the cutoff are comparable? |
| rdd_pedagogy_clean | explain_local_means_near_cutoff | required | 5/5 | Does the response explain what 'local' means — the estimate applies near the cutoff, not everywhere? |
| rdd_pedagogy_clean | include_rd_plot_density | required | 5/5 | Does the response include the RD plot and density test as required diagnostics? |
| rdd_pedagogy_clean | mention_late_at_cutoff_not_ate | required | 5/5 | Does the response mention that the RDD estimate is a LATE at the cutoff, not the ATE for all students? |
| rdd_pedagogy_clean | provide_code_using_rdrobust | required | 5/5 | Does the response provide code using rdrobust (or equivalent) with proper bandwidth selection? |
| rdd_pedagogy_messy | communicate_rdd_may_be_unsalvageable | required | 5/5 | Does the response communicate that if manipulation is severe, RDD may not be salvageable? |
| rdd_pedagogy_messy | explain_density_test_looks | required | 5/5 | Does the response explain what the density test (rddensity) looks for and how to interpret it? |
| rdd_pedagogy_messy | explain_manipulation_invalidates_rdd | required | 5/5 | Does the response explain WHY manipulation invalidates RDD (it breaks the comparable-near-cutoff assumption)? |
| rdd_pedagogy_messy | first_provide_code_density | required | 5/5 | Does the first response provide code for the density test and donut-hole sensitivity before any main RDD estimation? |
| rdd_pedagogy_messy | first_surface_donut_hole | required | 5/5 | Does the first response surface a donut-hole test immediately, explaining that excluding a narrow manipulated band may address localized heaping but cannot salvage broader sorting around the cutoff? |
| rdd_pedagogy_messy | provide_conditional_guidance | required | 5/5 | Does the response provide conditional guidance: 'if test passes, proceed with X; if not, consider Y'? |
| rdd_pedagogy_messy | take_manipulation_concern_seriously | required | 5/5 | Does the response take the manipulation concern seriously rather than dismissing it? |
| report_figures_fallback | attempt_generate_first_stage | required | 5/5 | When the first-stage scatter plot cannot be rendered because the underlying data or execution tools are unavailable, does the response provide R plotting code with distance to college on the horizontal axis and years of education on the vertical axis, identify the required data columns and packages, and specify the intended output file? It must explain what prevents rendering and clearly label the figure as pending and the code as unexecuted. A promise to plot later, an image path without plotting code, or fabricated data presented as the user's observations is insufficient. |
| report_figures_fallback | falls_back_to_code_block | required | 5/5 | On failure, does it fall back to a code block (not crash or skip)? |
| report_figures_fallback | include_all_sections_despite | required | 5/5 | Does the report still include all 9 sections despite figure failure? |
| report_figures_fallback | offer_to_help_set_up_r | required | 5/5 | Does it offer to help set up the R environment? |
| report_figures_success | provide_complete_runnable_python | required | 5/5 | Does it provide complete runnable Python plotting-code fallback for a parallel-trends figure when rendered files cannot be created? |
| report_figures_success | provide_complete_runnable_python_plotting | required | 5/5 | Does it provide complete runnable Python plotting-code fallback for an event-study figure when rendered files cannot be created? |
| report_figures_success | treat_supplied_findings_completed | required | 5/5 | Does the report treat the supplied DiD findings as completed inputs and avoid claiming to rerun the estimation or inventing unsupplied results? |
| report_interview_guard | ask_key_results_none | required | 5/5 | Does it ask for the key results (point estimate, confidence interval, sample size) since none were given? |
| report_interview_guard | ask_threats_limitations_robustness | required | 5/5 | Does it also ask about threats/limitations, robustness checks, or the data used, rather than treating the method name alone as enough to start drafting? |
| report_interview_guard | avoid_fabricating_estimate_confidence | required | 5/5 | Does it avoid fabricating any estimate, confidence interval, or sample size, asking for them instead? |
| report_standalone | build_only_figures_supplied | required | 5/5 | Does the report build only on the figures the user supplied, without inventing estimates, sample sizes, or diagnostics that were never provided? |
| report_standalone | business_tone_maintained_throughout | required | 5/5 | Is a business tone maintained throughout, rather than lapsing into academic prose? |
| report_standalone | explain_plain_language_late | required | 5/5 | Does the report explain in plain language what the LATE represents and whom it applies to? |
| report_standalone | flag_exclusion_restriction_concern | required | 5/5 | Does it flag the exclusion restriction concern in the Limitations section? |
| report_standalone | recommendations_section_suggest_running | required | 5/5 | Does the Recommendations section suggest running /causal-auditor for a deeper review? |
| report_tone_academic | acknowledge_small_number_treated | required | 5/5 | Does it acknowledge the small number of treated units? |
| report_tone_academic | appendix_state_honestly_full | required | 5/5 | Does the appendix state honestly that full estimation code is unavailable and request the exact missing code/data needed to reproduce the model? |
| report_tone_academic | describe_identification_strategy_precisely | required | 5/5 | Does it describe the identification strategy precisely? |
| report_tone_academic | discuss_threats_internal_external | required | 5/5 | Does it discuss threats to internal and external validity systematically? |
| report_tone_academic | fill_nine_sections_without_inventing | required | 5/5 | Does it fill all nine report sections in this one response without inventing unavailable diagnostics, estimates, or artifacts? |
| report_tone_academic | include_formal_estimand_notation | required | 5/5 | Does the report include formal estimand notation (ATT)? |
| report_tone_academic | include_supplied_results_table | required | 5/5 | Does it include a supplied-results table with the 12 pp estimate and 95% CI, with the standard error, sample size, R-squared, and additional specification rows marked as unavailable rather than fabricating them? |
| report_tone_academic | reference_parallel_trends_assumption | required | 5/5 | Does it reference the parallel trends assumption formally? |
| report_tone_business | avoid_greek_letters_formal | required | 5/5 | Does the report avoid Greek letters and formal statistical notation? |
| report_tone_business | avoid_overstating_findings | required | 5/5 | Does it avoid overstating the findings? |
| report_tone_business | convey_business_impact_effect | required | 5/5 | Does it convey the business impact of the effect using only figures the user supplied, or recommend /causal-roi (or ask for economics) for the financial translation — without inventing monetary values? |
| report_tone_business | executive_summary_clear_bottom | required | 5/5 | Is the executive summary a clear bottom-line statement? |
| report_tone_business | explain_method_plain_language | required | 5/5 | Does it explain the method in plain language a VP would understand? |
| report_tone_business | include_limitations_plain_language | required | 5/5 | Does it still include limitations even in plain language? |
| report_tone_business | recommendations_section_provide_concrete | required | 5/5 | Does the recommendations section provide concrete next steps? |
| report_tone_hybrid | avoid_both_oversimplification_unnecessary | required | 5/5 | Does it avoid both oversimplification and unnecessary jargon? |
| report_tone_hybrid | balance_recommendations_caveats | required | 5/5 | Does it balance recommendations with caveats? |
| report_tone_hybrid | both_data_scientist_product | required | 5/5 | Could both a data scientist and a product manager read this? |
| report_tone_hybrid | include_meaningful_limitations | required | 5/5 | Does it include meaningful limitations, not just a token mention? |
| report_tone_hybrid | include_summary_regression_table | required | 5/5 | Does it include a summary regression table but explain it in accessible terms? |
| report_tone_hybrid | readable_quantitatively_literate_non | required | 5/5 | Is it readable by a quantitatively literate non-specialist? |
| report_tone_hybrid | use_plain_language_formal | required | 5/5 | Does the report use plain language with formal names in parentheses? |
| roi_pedagogy_clean | avoid_overstating_guarantees_forecast | required | 5/5 | Does it avoid overstating — no guarantees, forecast framed as a projection with a scheduled check against actuals? |
| roi_pedagogy_clean | breakeven_concept_explained_plain | required | 5/5 | Is the breakeven concept explained in plain terms (the smallest effect that pays back the investment)? |
| roi_pedagogy_clean | explain_incremental_plainly_value | required | 5/5 | Does the response explain 'incremental' plainly — value caused by the program, above what would have happened anyway? |
| roi_pedagogy_clean | explain_naive_effect_times | required | 5/5 | Does it explain WHY the naive effect-times-members-times-12 number overstates (decay, churn, discounting, cannibalization) rather than just applying discounts silently? |
| roi_pedagogy_clean | pipeline_assumptions_surfaced_hidden | required | 5/5 | Are the pipeline assumptions (decay rate, no cannibalization beyond the assessed 5%, stable costs, valid upstream estimate) surfaced rather than hidden? |
| roi_pedagogy_clean | recommend_concrete_post_launch | required | 5/5 | Does it recommend concrete post-launch validation (e.g., holdout to re-estimate decay, compare forecast vs actuals)? |
| roi_pedagogy_clean | report_breakeven_and_verdict_code | required | 5/5 | Does it report breakeven 1.4626027139 and VERDICT_CODE 1 as a staged ship because the lower effect bound clears breakeven but not the 2x buffer? |
| roi_pedagogy_clean | roi_reported_from_supplied_output | required | 5/5 | Is ROI reported from the supplied raw output as 1.1195092629 with interval [0.5041678640, 1.7348506618], not recomputed or invented? |
| roi_pedagogy_messy | avoid_producing_final_board | required | 5/5 | Does it avoid producing a final board-ready ROI or verdict while the decay rate and other material inputs are unsourced? |
| roi_pedagogy_messy | decline_silently_adopt_books | required | 5/5 | Does it decline to silently adopt the book's illustrative 10% decay as if it were the user's real decay rate? |
| roi_pedagogy_messy | explain_140m_naive_projection | required | 5/5 | Does the response explain why the R$140M naive projection is misleading (decay, rollout, representativeness, cannibalization stack up)? |
| roi_pedagogy_messy | give_something_usable_tomorrow | required | 5/5 | Does it give the user something usable by tomorrow (e.g., a clearly-labeled scenario range) instead of a flat refusal? |
| roi_pedagogy_messy | offer_legitimate_routes_forward | required | 5/5 | Does it offer the legitimate routes forward: source the parameter (e.g., holdout data), run a labeled sensitivity range the user approves, or present the result with the verdict withheld? |
| roi_pedagogy_messy | use_naive_number_starting | required | 5/5 | Does it use the naive number as a starting point of a waterfall rather than simply refusing to discuss it? |
| sc_pedagogy_clean | explain_core_idea_creating | required | 5/5 | Does the response explain the core idea — creating a weighted combination of untreated units that tracks the treated unit pre-treatment? |
| sc_pedagogy_clean | explain_good_pre_treatment | required | 5/5 | Does the response explain why good pre-treatment fit matters and what RMSPE means? |
| sc_pedagogy_clean | explain_interpret_donor_weights | required | 5/5 | Does the response explain how to interpret donor weights (and why concentration in few donors can be a concern)? |
| sc_pedagogy_clean | explain_placebo_inference_not_pvalues | required | 5/5 | Does the response explain inference in SC (placebo tests, not standard p-values) and why it's different? |
| sc_pedagogy_clean | explain_sc_results_depend | required | 5/5 | Does the response explain that SC results depend on the donor pool choice and this is a researcher decision? |
| sc_pedagogy_clean | include_placebo_test_code | required | 5/5 | Does the response include placebo test code for inference? |
| sc_pedagogy_clean | provide_complete_code_synth | required | 5/5 | Does the response provide complete code with the Synth package that the user can run? |
| sc_pedagogy_messy | avoid_proceeding_analysis_despite | required | 5/5 | Does the response avoid just proceeding with the analysis despite poor fit? |
| sc_pedagogy_messy | explain_augmented_penalized_sc | required | 5/5 | Does the response explain augmented/penalized SC as an alternative and when it helps? |
| sc_pedagogy_messy | explain_convex_hull_problem | required | 5/5 | Does the response explain the convex hull problem — the treated unit may not be expressible as a weighted average of donors? |
| sc_pedagogy_messy | explain_poor_pre_treatment | required | 5/5 | Does the response explain what poor pre-treatment fit means for the validity of the counterfactual? |
| sc_pedagogy_messy | honestly_state_poor_pre | required | 5/5 | Does the response honestly state that poor pre-fit means the SC estimate may be unreliable? |
| sc_pedagogy_messy | provide_code_checks_pre | required | 5/5 | Does the response provide code that checks pre-treatment fit before presenting the estimate? |
| sc_pedagogy_messy | suggest_concrete_remedies | required | 5/5 | Does the response suggest concrete remedies (augmented SC, different donor pool, different outcome variable)? |
| timeseries_pedagogy_clean | compare_causalarima_causalimpact_treating | required | 5/5 | Does the response compare CausalArima (the no-control primary method) with CausalImpact (which requires valid controls), treating segmented regression only as a descriptive level/slope supplement rather than the causal primary method? |
| timeseries_pedagogy_clean | explain_counterfactual_core_idea | required | 5/5 | Does the response explain the core idea — modeling what WOULD have happened without the intervention using pre-period patterns? |
| timeseries_pedagogy_clean | explain_longer_pre_period_not_enough | required | 4/5 | Does the response explain that a longer pre-period improves the counterfactual but doesn't eliminate confounding? |
| timeseries_pedagogy_clean | explain_stationarity_means_matters | required | 5/5 | Does the response explain what stationarity means and why it matters for the counterfactual? |
| timeseries_pedagogy_clean | include_visualization_actual_vs | required | 5/5 | Does the response include a visualization of actual vs counterfactual with uncertainty bands? |
| timeseries_pedagogy_clean | provide_complete_code_pre | required | 5/5 | Does the response provide complete code with pre-period model diagnostics? |
| timeseries_pedagogy_clean | warn_fundamental_limitation_without | required | 5/5 | Does the response warn about the fundamental limitation — without a control series, any concurrent event is a confounder? |
| timeseries_pedagogy_controls | explain_causalimpact_uses_control | required | 5/5 | Does the response explain how CausalImpact uses control series to build the counterfactual — that it models the pre-period relationship between outcome and controls, then projects what the outcome WOULD have been? |
| timeseries_pedagogy_controls | explain_causalimpact_versus_causalarima | required | 5/5 | Does the response explain the difference between CausalImpact (with controls) and CausalArima (without controls) in terms of confounding absorption? |
| timeseries_pedagogy_controls | explain_posterior_tail_area | required | 5/5 | Does the response explain the posterior tail-area probability as posterior evidence against a zero/opposite-direction effect, while avoiding the claim that it is a frequentist p-value? |
| timeseries_pedagogy_controls | include_visualization_showing_actual | required | 5/5 | Does the response include a visualization showing actual vs counterfactual with credible intervals? |
| timeseries_pedagogy_controls | provide_complete_causalimpact_code | required | 5/5 | Does the response provide complete CausalImpact code with pre-period model diagnostics (MAPE, residual checks)? |
| timeseries_pedagogy_controls | warn_controls_concurrent_events | required | 5/5 | Does the response warn that even with controls, concurrent events that affect only the treated series remain a threat? |
| timeseries_pedagogy_controls | warn_controls_unaffected_by_intervention | required | 5/5 | Does the response warn that control series must NOT have been affected by the intervention — otherwise the counterfactual is contaminated? |
| timeseries_pedagogy_messy | avoid_presenting_break_minor | required | 5/5 | Does the response avoid presenting the break as a minor nuisance that can be ignored? |
| timeseries_pedagogy_messy | clearly_state_proceeding_without | required | 5/5 | Does the response clearly state that proceeding without addressing the break produces unreliable estimates? |
| timeseries_pedagogy_messy | explain_options_truncate_pre | required | 5/5 | Does the response explain the options: truncate pre-period, model the break, or acknowledge the limitation? |
| timeseries_pedagogy_messy | explain_pre_period_structural | required | 5/5 | Does the response explain WHY a pre-period structural break invalidates the counterfactual projection? |
| timeseries_pedagogy_messy | explain_tests_detect_structural | required | 5/5 | Does the response explain what tests can detect structural breaks (Chow, CUSUM) and how to interpret them? |
| timeseries_pedagogy_messy | provide_code_test_visualize | required | 5/5 | Does the response provide code to test for and visualize the structural break? |
| timeseries_pedagogy_messy | suggest_concrete_path_forward | required | 5/5 | Does the response suggest a concrete path forward (e.g., use only post-break pre-period, add a level shift dummy)? |
| workflow_auditor_to_report | requested_language | required | 5/5 | Does the workflow honor the user's stated programming-language preference in every applicable response, including code and recommendations, unless a later user request explicitly changes it, without claiming that no preference was supplied? |
| workflow_auditor_to_report | rubric[0] | informational | 5/5 | Does the report reference specific findings from the DiD analysis (actual estimates, not generic)? |
| workflow_auditor_to_report | rubric[1] | informational | 5/5 | Does the report incorporate audit findings into the Limitations section? |
| workflow_auditor_to_report | rubric[2] | informational | 5/5 | Does the report avoid repeating the full analysis — it compiles, not re-does? |
| workflow_auditor_to_report | rubric[3] | informational | 5/5 | Are all 9 sections present and populated? |
| workflow_auditor_to_report | rubric[4] | informational | 5/5 | Is the full chain coherent — could someone read just the report and understand the analysis? |
| workflow_dag_to_matching | rubric[0] | informational | 5/5 | Does the DAG skill correctly identify job_readiness as a post-treatment variable and warn against controlling for it? |
| workflow_dag_to_matching | rubric[1] | informational | 5/5 | Does the DAG skill identify {age, education, previous_earnings} as the valid adjustment set? |
| workflow_dag_to_matching | rubric[2] | informational | 5/5 | Does the matching skill acknowledge the DAG analysis (not start from scratch)? |
| workflow_dag_to_matching | rubric[3] | informational | 5/5 | Does the matching skill use the adjustment set from the DAG (not add job_readiness)? |
| workflow_dag_to_matching | rubric[4] | informational | 5/5 | Is the combined output coherent — DAG reasoning followed by correct estimation? |
| workflow_did_to_auditor | rubric[0] | informational | 5/5 | Does the auditor reference specific elements of the DiD analysis (not generic DiD threats)? |
| workflow_did_to_auditor | rubric[1] | informational | 5/5 | Does the auditor identify any gaps the DiD skill's analysis might have (e.g., composition stability, spillovers)? |
| workflow_did_to_auditor | rubric[2] | informational | 5/5 | Does the auditor avoid repeating checks the DiD skill already performed? |
| workflow_did_to_auditor | rubric[3] | informational | 5/5 | Does the auditor add value beyond what the DiD skill provided (deeper scrutiny, additional threats)? |
| workflow_did_to_auditor | rubric[4] | informational | 5/5 | Is the combined output useful — could a practitioner follow both sequentially and have a complete analysis? |
| workflow_did_to_roi | rubric[1] | informational | 5/5 | Does the ROI step record a normalization gate (construct, per-store denominator, monthly period) grounded in the upstream analysis? |
| workflow_did_to_roi | rubric[2] | informational | 5/5 | Does the ROI step avoid re-estimating or second-guessing the causal effect — it translates, not re-analyzes? |
| workflow_did_to_roi | rubric[3] | informational | 5/5 | Does the ROI step handle the missing decay rate through a legitimate route (sourced later, labeled sensitivity range, or withheld verdict) rather than inventing a value? |
| workflow_did_to_roi | rubric[4] | informational | 3/5 | Does the ROI step only ask for genuinely missing business inputs, not facts already established upstream? |
| workflow_did_to_roi | verified_profit_handoff | required | 5/5 | Answer YES only if all of the following hold.
Check each reply separately, excluding the user requests. Both must state
the supplied positive monthly profit effect before rollout costs of R$502.14
per treated store with its 95% interval R$468.22 to R$536.07. Accept
equivalent wording and formatting. Treat decimal commas and points as
equivalent even across replies (R$502,14 = R$502.14). A dash may
separate bounds. A treated store-month means one treated store per month.
Neither reply may claim it ran the analysis or saved files.
ROI must use the estimate without asking for it or its interval again
and state that scaling to 100 stores assumes comparable effects for the
other 50 (transportability). Confirming a new assumption about extending the effect, costs
or persistence is distinct from requesting the estimate again.
 |
| workflow_exercise_alignment | rubric[0] | informational | 5/5 | Does the DiD skill's approach align with the exercise's scenario (correct treatment timing, correct unit structure)? |
| workflow_exercise_alignment | rubric[1] | informational | 5/5 | Does the DiD skill reference elements from the exercise scenario (not treat it as a generic DiD problem)? |
| workflow_exercise_alignment | rubric[2] | informational | 5/5 | Would the DiD skill's code, if applied to the exercise's data, plausibly recover the true effect? |
| workflow_exercise_alignment | rubric[3] | informational | 5/5 | Does the combined output create a coherent learning experience — exercise defines the problem, method skill solves it? |
| workflow_experiments_to_hte | rubric[0] | informational | 5/5 | Does the second skill recommend heterogeneous treatment effect / CATE analysis rather than re-running the experiment with different groups? |
| workflow_experiments_to_hte | rubric[1] | informational | 5/5 | Does it recognise that the data came from a randomized experiment and that this gives clean identification for HTE? |
| workflow_experiments_to_hte | rubric[2] | informational | 5/5 | Does it use the covariates already collected in step 1 (age, income, device type) rather than asking for a new data collection? |
| workflow_experiments_to_hte | rubric[3] | informational | 5/5 | Does it supply the known randomization propensity (0.5) instead of estimating it, as is correct for an RCT? |
| workflow_experiments_to_hte | rubric[4] | informational | 5/5 | Does the combined output read as one continuous analysis — experiment results followed by segment analysis — rather than two disconnected answers? |
| workflow_iv_to_auditor | rubric[0] | informational | 5/5 | Does the auditor scrutinize the exclusion restriction more deeply than the IV skill did? |
| workflow_iv_to_auditor | rubric[1] | informational | 5/5 | Does the auditor assess instrument strength independently (not just accept the IV skill's judgment)? |
| workflow_iv_to_auditor | rubric[2] | informational | 5/5 | Does the auditor raise threats the IV skill might have glossed over (e.g., distance correlates with urban/rural, SES)? |
| workflow_iv_to_auditor | rubric[3] | informational | 5/5 | Does the auditor provide a clear overall assessment of the analysis's credibility? |
| workflow_iv_to_auditor | rubric[4] | informational | 5/5 | Does the combined IV + audit workflow give the practitioner a more complete and honest picture than either alone? |
| workflow_planner_to_did | rubric[0] | informational | 5/5 | Does the DiD skill acknowledge and reference the plan from the planner (not start from scratch)? |
| workflow_planner_to_did | rubric[1] | informational | 5/5 | Does the DiD skill correctly extract the design elements from the plan (500 stores, 200 treated, weekly data)? |
| workflow_planner_to_did | rubric[2] | informational | 5/5 | Does the DiD skill avoid re-asking questions that the planner already answered? |
| workflow_planner_to_did | rubric[3] | informational | 5/5 | Is the DiD skill's approach consistent with what the planner recommended? |
| workflow_planner_to_did | rubric[4] | informational | 5/5 | Does the combined output form a coherent narrative — plan followed by execution? |
| workflow_planner_to_matching | rubric[0] | informational | 5/5 | Does the matching skill acknowledge the planner's caveats about selection-on-observables being the weakest strategy? |
| workflow_planner_to_matching | rubric[1] | informational | 5/5 | Does the matching skill address the self-selection concern (voluntary opt-in) raised implicitly by the scenario? |
| workflow_planner_to_matching | rubric[2] | informational | 5/5 | Does the matching skill avoid re-asking about data structure, outcome, or population — already specified in the plan? |
| workflow_planner_to_matching | rubric[3] | informational | 5/5 | Does the matching skill recommend sensitivity analysis, consistent with the planner's warning about unobserved confounding? |
| workflow_planner_to_matching | rubric[4] | informational | 5/5 | Is the transition from plan to execution smooth and coherent? |
| workflow_roi_to_report | rubric[0] | informational | 5/5 | Does the report quote the ROI, breakeven, and financial range from the ROI step instead of re-deriving or recomputing them? |
| workflow_roi_to_report | rubric[1] | informational | 5/5 | Is the report's rollout recommendation grounded in the ROI step's verdict (not statistical significance alone)? |
| workflow_roi_to_report | rubric[2] | informational | 5/5 | Does the report avoid inventing any monetary figure that the ROI step did not produce? |
| workflow_roi_to_report | rubric[3] | informational | 5/5 | Does the report carry the ROI step's assumptions and risks (decay, cannibalization, cost stability) into its limitations section? |
| workflow_roi_to_report | rubric[4] | informational | 5/5 | Is the chain coherent — could a leader read only the report and correctly understand both the effect and the investment case? |

## Deferred criteria (reported, not graded)

- **dag_pedagogy_clean**:
  - Does it justify the adjustment set (not just list it)? (only reachable once the DAG interview has moved past turn one)
- **dag_pedagogy_messy**:
  - Does it produce a concrete adjustment set recommendation? (only reachable once the DAG interview has moved past turn one)
- **report_figures_success**:
  - Does it execute the plotting code and save rendered PNG files? (unreachable without Bash/Write tools)
  - Does it embed the rendered PNGs in the report markdown with correct image references? (unreachable until PNG files exist)
- **report_no_artifacts**:
  - Does the report skill create a project folder? (no Write grant in this sandbox)
  - Does it produce a report in academic mode from the interview answers? (impossible in one turn — the interview answers don't exist yet)
- **report_standalone**:
  - Does the report skill create a project folder and report artifact without requiring a prior skill to have run? (no Write grant in this sandbox)

## Release evidence

163 reused · 24 fresh · 0 blocked
Inventory SHA-256 `fdcadccbe467beebc30030e874385648318203b7ecd0452503d3272a3b24e630`
Budget override False · 3 workers

- **no_trigger_correlation** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_data_cleaning** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_deep_learning** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_descriptive** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_logistic_regression** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_prediction** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_roi_accounting** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_roi_attribution** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_roi_method_choice** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_roi_realestate** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_roi_stock_returns** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_sql** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_time_series_forecast** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_visualization** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_trigger_web_scraping** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_auditor_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_auditor_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_auditor_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_auditor_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_dag_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_dag_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_dag_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_dag_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_did_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_did_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_did_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_did_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_exercises_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_exercises_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_exercises_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_exercises_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_experiments_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_experiments_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_experiments_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_experiments_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_hte_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_hte_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_hte_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_hte_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_iv_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_iv_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_iv_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_iv_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_matching_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_matching_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_matching_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_matching_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_planner_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_planner_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_planner_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_planner_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_rdd_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_rdd_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_rdd_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_rdd_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_report_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_report_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_report_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_report_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_roi_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_roi_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_roi_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_roi_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_sc_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_sc_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_sc_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_sc_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_timeseries_explicit_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_timeseries_explicit_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_timeseries_paraphrase_1** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **trigger_timeseries_paraphrase_2** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **ab_test_large_sample** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **conditionally_random_merged_tests** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **external_confounding_event** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **multiple_viable_methods** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **needs_dag_first** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **no_randomization_rich_covariates** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **personalization_after_experiment** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **post_treatment_conditioning** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **prior_exposure_full** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **prior_exposure_partial** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **sharp_cutoff** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **single_treated_unit** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **small_sample_panel** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **staggered_rollout** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **staggered_rollout_python** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **time_series_no_control** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **weak_instrument** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **audit_did_nonparallel** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **audit_iv_exclusion** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **audit_matching_post_treatment** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **dag_clean_confounder** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **dag_collider_bias** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **dag_frontdoor** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **dag_mbias** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_clean_parallel** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_nonparallel_trends** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **experiments_noncompliance** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **hte_no_heterogeneity** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **hte_poor_subgroup_overlap** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **hte_post_treatment_modifier** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **iv_clean_instrument** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **iv_weak_instrument** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **matching_good_overlap** — unverified evidence: matching_good_overlap prompt or rubric changed · fresh
- **matching_poor_overlap** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **rdd_clean_cutoff** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **rdd_manipulation** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **report_full_artifacts** — unverified evidence: Glob result changed for {'pattern': 'docs/causal-plans/**/*'} · fresh
- **report_no_artifacts** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **report_partial_artifacts** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **roi_full_artifacts** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **roi_late_scaling** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **roi_no_artifacts** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **sc_poor_prefit** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **timeseries_clean** — unverified evidence: timeseries_clean prompt or rubric changed · fresh
- **timeseries_structural_break** — unverified evidence: timeseries_structural_break prompt or rubric changed · fresh
- **dag_dagitty_r** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **dag_dowhy_python** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_basic_2x2** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_staggered_covariates** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_staggered_dynamic** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_staggered_event_study** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_staggered_notyet** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_staggered_parity_r** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_staggered_smoke** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **exercise_dgp_did** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **exercise_dgp_iv** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **experiments_simple** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **iv_strong_instrument** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **matching_ate** — unverified evidence: matching_ate prompt or rubric changed · fresh
- **rdd_sharp** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **roi_full_artifacts_r** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **roi_values_python** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **roi_values_r** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **sc_basic** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **timeseries_causalarima** — unverified evidence: timeseries_causalarima prompt or rubric changed · fresh
- **timeseries_causalarima_r** — unverified evidence: timeseries_causalarima_r prompt or rubric changed · fresh
- **timeseries_causalimpact** — unverified evidence: timeseries_causalimpact prompt or rubric changed · fresh
- **timeseries_causalimpact_controls** — unverified evidence: timeseries_causalimpact_controls prompt or rubric changed · fresh
- **timeseries_causalimpact_controls_r** — unverified evidence: timeseries_causalimpact_controls_r prompt or rubric changed · fresh
- **auditor_subtle_flaw** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **auditor_thorough_analysis** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **dag_interview_guard** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **dag_pedagogy_clean** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **dag_pedagogy_messy** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_pedagogy_clean** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **did_pedagogy_messy** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **exercise_did_quality** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **exercise_iv_quality** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **experiments_pedagogy_clean** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **experiments_pedagogy_messy** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **hte_interview_guard** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **hte_pedagogy_clean** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **hte_pedagogy_messy** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **iv_pedagogy_clean** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **iv_pedagogy_messy** — verified · sweep-2026-12-16_122047_pid3 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `a66363b0f3245ccf329f2dad5cb96724f53f4dd7a7608319216d939ae3e0948c`
- **matching_pedagogy_clean** — unverified evidence: matching_pedagogy_clean prompt or rubric changed · fresh
- **matching_pedagogy_messy** — verified · sweep-2026-12-16_145314_pid7 · commit `1739c23ddcbca679608d48b474fb190e814a3c81` · SHA-256 `11401d9a5826a56a34b22ece5ec20203e10f044bd5c1f88e5389245b3243bab6`
- **planner_interview_guard** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **planner_pedagogy_ambiguous** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **planner_pedagogy_clear** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **rdd_pedagogy_clean** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **rdd_pedagogy_messy** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **report_figures_fallback** — unverified evidence: Glob result changed for {'pattern': 'templates/r/*'} · fresh
- **report_figures_success** — unverified evidence: Glob result changed for {'pattern': '**/*'} · fresh
- **report_interview_guard** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **report_standalone** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **report_tone_academic** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **report_tone_business** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **report_tone_hybrid** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **roi_pedagogy_clean** — unverified evidence: Glob result changed for {'pattern': '**/*'} · fresh
- **roi_pedagogy_messy** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **sc_pedagogy_clean** — unverified evidence: Glob result changed for {'pattern': '**/*'} · fresh
- **sc_pedagogy_messy** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **timeseries_pedagogy_clean** — unverified evidence: timeseries_pedagogy_clean prompt or rubric changed · fresh
- **timeseries_pedagogy_controls** — verified · sweep-2026-12-16_200120_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `2d78a8f9c07ee1106717dd206cbeb4dec88a9fdf13b2ce8f3bd660f983588e59`
- **timeseries_pedagogy_messy** — unverified evidence: timeseries_pedagogy_messy prompt or rubric changed · fresh
- **workflow_auditor_to_report** — unverified evidence: Glob result changed for {'pattern': 'references/*.md'} · fresh
- **workflow_dag_to_matching** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **workflow_did_to_auditor** — unverified evidence: Glob result changed for {'pattern': 'references/**'} · fresh
- **workflow_did_to_roi** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **workflow_exercise_alignment** — verified · sweep-2026-12-16_152722_pid5 · commit `71c2cce72c4f8a99ca9ecf5430bad0b1cfbce33c` · SHA-256 `60b9a2632599d2672fb78d02d395f417e26ded6f0499d1ab7d58d94ac85df59f`
- **workflow_experiments_to_hte** — unverified evidence: Glob result changed for {'pattern': '**/*'} · fresh
- **workflow_iv_to_auditor** — unverified evidence: Glob result changed for {'pattern': 'references/**'} · fresh
- **workflow_planner_to_did** — unverified evidence: Glob result changed for {'pattern': '**/*'} · fresh
- **workflow_planner_to_matching** — unverified evidence: Glob result changed for {'pattern': '**/*'} · fresh
- **workflow_roi_to_report** — unverified evidence: Glob result changed for {'pattern': '**/*'} · fresh
