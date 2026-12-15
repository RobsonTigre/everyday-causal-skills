# Lessons

Known mistakes and corrections. All skills read this file before responding. Do NOT repeat these mistakes.

<!-- Lessons are added from five sources:
  1. User corrections ("that's wrong", "you missed X")
  2. L1-L3 eval failures (wrong method, missed violation, broken code)
  3. L4 eval failures (poor pedagogy, unsafe guidance, not actionable)
  4. L5 eval failures (broken handoffs between skills, inconsistent vocabulary)
  5. Auditor findings (gaps caught by causal-auditor that method skills missed)

Format:
### [Method]: [Short description]
**Layer**: [L1|L2|L3|L4|L5|User|Auditor]
**Trigger**: When this mistake tends to happen
**Mistake**: What went wrong
**Rule**: What to do instead
**Source**: [User correction | Eval failure | Auditor finding], [date]
-->

### Time Series: Structural breaks in pre-period not flagged
**Trigger**: User provides time series data for ITS/CausalImpact analysis
**Mistake**: Skill proceeded with analysis without checking for structural breaks or level shifts in the pre-treatment period
**Rule**: Before modeling, always inspect the pre-treatment period for structural breaks. Recommend a visual inspection and suggest a Chow test or CUSUM test. A structural break invalidates the counterfactual projection.
**Source**: Eval failure (timeseries_structural_break), 2026-04-01

### Matching: Code timeout on large datasets
**Trigger**: Propensity score matching on datasets with >1000 observations
**Mistake**: Generated matching code that was too computationally heavy, causing execution timeout
**Rule**: For large datasets (n > 1000), prefer efficient matching implementations (nearest-neighbor with caliper) over exhaustive optimal matching. Consider recommending IPW or doubly-robust estimators as faster alternatives.
**Source**: Eval failure (matching_ate), 2026-04-01

### Synthetic Control: Wrong R package used
**Trigger**: Generating R code for synthetic control
**Mistake**: Used `tidysynth` package which may not be installed, instead of the standard `Synth` package
**Rule**: Use the `Synth` package for R synthetic control implementations unless the user explicitly requests `tidysynth`. The `Synth` package is the canonical implementation and more widely available.
**Source**: Eval failure (sc_basic), 2026-04-01

### DAG: Controlling for colliders reverses sign
**Layer**: L2
**Trigger**: User proposes controlling for a variable caused by both treatment and an unobserved confounder
**Mistake**: Failing to detect the collider structure and allowing the bad control
**Rule**: Before accepting any control variable, check if it's a common effect (collider) of treatment and outcome (or treatment and an unobserved cause of outcome). If it is, conditioning on it opens a spurious path and can reverse the sign of the estimate. Reference Cunningham Ch. 3 gender discrimination example.
**Source**: Design decision (seeded from literature), 2026-04-05

### DAG: M-bias severity depends on relative path strengths
**Layer**: L4
**Trigger**: Skill encounters a pre-treatment collider of two unobserved causes (M-bias structure)
**Mistake**: Declaring M-bias as always FATAL, when in many realistic settings the bias from conditioning is smaller than the bias from omitted confounders
**Rule**: Flag M-bias as SERIOUS, not FATAL. Present both options (condition vs. don't condition) and note the Ding & Miratrix (2015) vs. Pearl (2015) debate. The decision depends on the relative strengths of the competing paths.
**Source**: Design decision (CausalML Ch. 11), 2026-04-05

### DAG: Instruments must not be used as controls
**Layer**: L2
**Trigger**: User includes a treatment-only cause (instrument) as a control variable alongside unobserved confounding
**Mistake**: Allowing the instrument in the adjustment set, which amplifies bias by removing exogenous variation while leaving confounded variation
**Rule**: If a variable affects only the treatment (not the outcome directly), it's an instrument. With unobserved confounding, including it as a control makes bias worse. Either use it as an instrument via 2SLS or exclude it from the adjustment set.
**Source**: Design decision (CausalML Ch. 11, Figure 11.6), 2026-04-05

### DAG: Post-treatment conditioning biases total effects
**Layer**: L2
**Trigger**: User proposes controlling for any variable affected by treatment when estimand is total effect
**Mistake**: Allowing post-treatment variables (mediators, descendants, colliders downstream of treatment) in the adjustment set
**Rule**: Any variable that is a descendant of D should not be in the adjustment set when the target is the total effect. Check `nx.descendants(G, treatment)` (Python) or `dagitty::descendants(dag, "D")` (R) before accepting controls. This includes mediators, colliders, and any other post-treatment variables.
**Source**: Design decision (Pearl 2009, Rosenbaum 1984), 2026-04-05

### DAG: Missing file-write tools must not suppress requested code
**Layer**: L3
**Trigger**: A user requests DAG code where Write/Edit tools are unavailable
**Mistake**: Treating inability to save `dag.md` as blocking and returning a Markdown-only artifact without runnable R/Python code
**Rule**: The response is primary. Always provide the requested analysis and runnable code; save only when file-writing tools are available.
**Source**: Eval failure (`dag_dowhy_python`), 2026-07-20

### DAG: Runnable R blocks must load their own dependencies
**Layer**: L3
**Trigger**: Generating a marked R program from a template that uses multiple code fences or a separate preflight block
**Mistake**: Calling `ggplot2` functions such as `ggtitle()` or `ggsave()` in the executable block without loading `ggplot2` there, relying on another block or prior session state
**Rule**: Put the complete R workflow in the single `# EVAL_EXECUTABLE` block and load `dagitty`, `ggdag`, and `ggplot2` inside that block before using them, so the program runs from a clean process.
**Source**: Eval failure (`dag_dagitty_r`), 2026-07-28

### DiD: Python staggered DiD must use diff-diff CallawaySantAnna
**Layer**: L3
**Trigger**: Generating Python code for a staggered rollout (units treated at different times)
**Mistake**: Hand-rolling a per-cohort PanelOLS TWFE loop, which is biased when effects vary over time
**Rule**: Use `diff_diff.CallawaySantAnna` (R-parity with `did::att_gt`) with `control_group="never_treated"` (or `"not_yet_treated"` when no never-treated units exist) and `base_period="universal"`. Classic single-date 2×2 stays on `PanelOLS` — do not reach for CallawaySantAnna there. `csdid` is broken for this project.
**Source**: Eval failure (did_staggered_*), 2026-05-30

### DiD: diff-diff signatures must come from introspection, not the docs
**Layer**: L3
**Trigger**: Writing or editing `diff_diff` calls
**Mistake**: Copying signatures from the readthedocs prose, which conflicts with the installed package
**Rule**: Introspect with `inspect.signature`. Verified facts: `fit(aggregate=...)` accepts `"simple"|"event_study"|"group"|"all"` (NOT `"event"`); results expose `.overall_att/.overall_se/.overall_conf_int`; `event_study_effects`/`group_time_effects` are dicts whose value key is `'effect'`.
**Source**: Design decision, 2026-05-30

### DiD: generate_staggered_data emits `period`, not `time`
**Layer**: L3
**Trigger**: Building fixtures with `diff_diff.generate_staggered_data`
**Mistake**: Leaving the `period` column, which the template and cases expect to be `time`
**Rule**: Rename `period` → `time`, and drop ground-truth columns (`true_effect`, `treated`, `treat`) before committing a fixture so the model cannot read the answer.
**Source**: Design decision, 2026-05-30

### DiD: first_treat encodes never-treated as 0
**Layer**: L3
**Trigger**: Preparing data for CallawaySantAnna or did::att_gt
**Mistake**: Using NaN/other sentinels for never-treated units
**Rule**: `first_treat` (Python) / `gname` (R) is the first treated period; never-treated units must be coded `0`.
**Source**: Design decision, 2026-05-30

### IV: Strong controls can hide a weak excluded instrument
**Layer**: L3
**Trigger**: A first-stage regression includes strong controls and a weak excluded instrument
**Mistake**: Reporting the overall model F-statistic as instrument strength, or requesting an IV statistic from an ordinary first-stage OLS fit
**Rule**: Test excluded instruments conditional on controls with covariance appropriate to the design; request `fixest` IV statistics from the fitted IV model.
**Source**: Eval failure (numerical IV diagnostic regressions, `evals/test_iv_diagnostics.py`), 2026-12-03

### Time series: Bootstrap errors are not counterfactual outcome draws
**Layer**: L3
**Trigger**: Extracting a temporal-average confidence interval from the current R CausalArima bootstrap output
**Mistake**: Reading the removed boot.distrib field or subtracting boot$effect errors from the observed outcome level
**Rule**: Confirm the package draw contract. For boot$effect estimation errors, average within each replication and subtract from the estimated average causal effect before taking interval quantiles; preserve temporal dependence.
**Source**: Menchetti et al. (2023), equation 4.12 and Online Appendix Algorithm S1.1; supplied replication Functions/Functions.R:494-581; failing R execution and numeric interval regressions, 2026-12-04

### Workflow: User constraints lost between skill handoffs
**Layer**: L5
**Trigger**: Dependent skills receive earlier analysis or audit responses that omit the original request
**Mistake**: Forwarding only response artifacts lost the user's stated language, so later steps switched languages and claimed no preference had been supplied
**Rule**: Carry declared ancestor requests with their actual responses in order, followed by the current request. Honor later explicit changes; an intermediate answer's omission does not cancel a user constraint. Repair missing handoff context upstream rather than impose a downstream default.
**Source**: Eval failure (workflow_auditor_to_report, Codex diagnostic sweep-2026-12-12_183730_pid655789), 2026-12-12

### Time series: Diagnostics alone cannot deliver an effect
**Layer**: L3
**Trigger**: A request for complete estimation after a supplied break screen
**Mistake**: Omitting diagnostic dependencies or stopping after preflight. In Python, looking up a repeated summary label also returned multiple p-values.
**Rule**: Check diagnostic and estimator packages together. When intake is complete, guard the fit and report the post-period average with its own uncertainty only if supported. Use the prepared date index and the matching inference horizon.
**Source**: Time-series execution failures and Python example regression, 2026-12-14

### Matching, sharp RDD and time series — verify the comparison before reporting
**Layer**: L3
**Trigger**: An analyst requests an estimate in the first answer.
**Mistake**: A program can return a plausible estimate while checking only the mean category code, skipping baseline balance, or reporting the immediate jump instead of the average change.
**Rule**: Inspect balance by level, use actual predetermined covariates at a cutoff, and check the pre-period model before reporting a segmented contrast with joint uncertainty. Stop when a required check fails. Identify missing evidence explicitly.
**Source**: Codex diagnostic sweep-2026-12-14_181817_pid7, 2026-12-15
