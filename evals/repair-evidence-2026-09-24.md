# Causal skill repairs — 2026-09-24

## Scope

Consolidates the completed September 23–24 revisions to planner recommendations,
IV interpretation and weak-identification guidance, report figure fallbacks,
shared references, IV template comments/messages, and four evaluation criteria.
Two existing structural assertions follow the approved planner wording.
Estimator expressions and numerical branch thresholds are unchanged by the
instruction-consistency patch. Canonical historical labels and scores are unchanged.

The latest experiment applied 63 approved replacements across nine files and
completed 55 new responses (20 baseline, 35 revised), with 15 earlier planner
responses reused. Its verifier checked 375 new judgments and exact quotations,
frozen inputs and criteria, and preservation of 890 other captured files.

## Behavioral result: acceptance failed; sprint closed with gaps deferred

All questions for a scenario must pass in the same response for a complete pass.

| Scenario | Baseline complete passes | Revised complete passes |
|---|---:|---:|
| Planner: renovation confounding | 0/5 | 4/5 |
| Planner: clear retail design | 5/5 | 4/5 |
| Planner: missing information | 4/5 | 5/5 |
| Planner: ambiguous ride-sharing | 1/5 | 1/5 |
| IV: clean setup | 4/5 | 5/5 |
| IV: weak identification | 0/5 | 0/5 |
| Report: figure fallback | 5/5 | 5/5 |

The required single-follow-up check passed 4/5 rather than 5/5. Four additional
checks had fewer confirmed passes: planner method trade-offs, conditional primary
recommendations, weak-instrument bias explanation, and bias direction toward OLS.
The Stock–Yogo explanation passed 0/5 in both versions. These small samples do not
establish a general reliability rate or a systematic regression.

All 20 IV answers reported templates unavailable despite supplied directories;
successful template retrieval/copying was not demonstrated. Generated analysis
code was not executed. Actual plotting failures, the report's DiD definition,
and the fatal exclusion-violation branch were not behavior-tested. Some reports
still overclaimed instrument strength before qualifying the claim later.

This consolidation is not a release certification or a claim that every generated
answer is correct. The sprint is closed; these gaps remain future work.

## Local verification before consolidation

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  evals/test_validate_cases.py evals/test_manifests.py \
  evals/test_layer4_targeted_skill_repairs.py \
  evals/test_recovery_spec_contracts.py \
  evals/results/instruction-consistency-2026-09-24/test_driver.py \
  evals/results/instruction-consistency-2026-09-24/test_iv_messages.py
# 102 passed

.venv/bin/python evals/validate_cases.py
# All 187 cases valid

.venv/bin/python evals/results/instruction-consistency-2026-09-24/verify.py
# Integrity passed; behavioral_acceptance remains false

git diff --check
# Passed
```

The experiment-specific commands above require the retained local archives;
they are not clean-clone test commands. Full snapshots, raw responses, reviews,
approvals, and diagnostic plans remain in the originating local workspace under
`evals/results/` and `tasks/`. This tracked summary does not replace those records.

The broad offline suite was also run with Python 3.12:

```sh
EVAL_PYTHON="$PWD/.hermes-eval-venv/bin/python" \
  .hermes-eval-venv/bin/python -m pytest -q -p no:cacheprovider \
  evals --ignore=evals/results
# Candidate and exported main: 576 passed, 4 failed, 2 skipped
```

Both trees produced the same four failing test IDs: the two R timeseries execution
tests and the release-environment/dependency-import checks in `test_sweep.py`.
The R failures report unavailable `CausalArima` and `CausalImpact`; Python release
checks report missing declared packages. The baseline used the same interpreter
and local configuration. No candidate-only failing test IDs were found. The
full suite is not green; environment repair is outside this consolidation.
