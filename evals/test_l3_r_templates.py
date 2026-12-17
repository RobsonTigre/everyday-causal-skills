"""Execution regression tests: the R timeseries template's own code, run for real.

Every other guard in this suite is offline by design (`test_shipped_apis.py`,
`test_template_ordering.py`, ...) -- this file is the deliberate exception. It exists
because a hand-written R script that merely proves "R can solve this problem" is not the
same claim as "the template's own code pattern, copied verbatim per
skills/causal-timeseries/SKILL.md's 'exactly, then adapt only variable names' rule, runs
against a real case's data." The R CausalArima block passed raw character dates into
`CausalArima(dates = df$date, ...)` for months without anything ever running that literal
code against a real dataset -- discovered only by extracting and executing the template's
actual text, not a paraphrase of it.

Extracts the literal fenced R blocks from templates/r/timeseries.md, substitutes only the
documented placeholder covariate names and case-specific date literals (the same
adaptations SKILL.md already asks a live model to make -- never a structural change), and
runs the assembled script through scorer._score_layer3 against the real L3 fixture CSVs.

Skipped entirely if Rscript is unavailable, keeping the rest of the offline suite
dependency-free.

Run: python3 -m pytest evals/test_l3_r_templates.py -v   (from repo root)
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scorer import _execute_code, _score_layer3  # noqa: E402

_REPO_ROOT = Path(__file__).resolve().parent.parent
_TEMPLATE = _REPO_ROOT / "templates" / "r" / "timeseries.md"

pytestmark = pytest.mark.skipif(
    shutil.which("Rscript") is None,
    reason="Rscript not available -- these tests execute the real R template")


def _r_blocks(text: str) -> list[str]:
    return re.findall(r"```r\n(.*?)```", text, re.DOTALL)


def _preflight_block() -> str:
    """The 'Prerequisites' fenced block -- the library() calls every downstream block
    depends on (tidyverse's `%>%`, in particular). Always the first `r` block."""
    return _r_blocks(_TEMPLATE.read_text())[0]


def _data_prep_block() -> str:
    """The 'Data Preparation' fenced block -- date conversion + ts_data construction.
    Always the second `r` block, right after the Prerequisites preflight block."""
    return _r_blocks(_TEMPLATE.read_text())[1]


def _block_containing(marker: str) -> str:
    for block in _r_blocks(_TEMPLATE.read_text()):
        if marker in block:
            return block
    raise AssertionError(f"no R block in {_TEMPLATE} contains {marker!r}")


@pytest.mark.parametrize("path,marker,object_name", [
    ("templates/r/timeseries.md", "CausalArima(", "ca_fit"),
    ("skills/causal-timeseries/SKILL.md", "result <- CausalArima(", "result"),
])
def test_causalarima_interval_inverts_average_bootstrap_errors(path, marker, object_name):
    block = next(b for b in _r_blocks((_REPO_ROOT / path).read_text()) if marker in b)
    interval_code = "\n".join(line for line in block.splitlines()
                              if "avg_effect_boot" in line or "avg_effect_ci" in line)
    # Error-column means are 0, 1, 2, 3; invert their quantiles around effect 10.
    script = (
        f"{object_name} <- list(causal.effect = c(8, 12), "
        "boot = list(effect = matrix(c(-2, 2, -1, 3, 4, 0, 5, 1), nrow = 2)))\n"
        "y_post <- c(108, 112)\n"
        f"printed <- capture.output({{\n{interval_code}\n}})\n"
        'bounds <- scan(text = sub("95% CI for temporal average effect: ", "", printed), '
        "quiet = TRUE)\n"
    )
    # Both extraction examples must shift with the effect, not with outcome levels.
    for shift in (0, 20):
        shifted = script.replace("c(8, 12)", f"c({8 + shift}, {12 + shift})")
        shifted += ('cat(sprintf("ESTIMATE:%f\\n", mean('
                    f'{object_name}$causal.effect)))\n'
                    'cat(sprintf("CI_LOWER:%f\\n", bounds[1]))\n'
                    'cat(sprintf("CI_UPPER:%f\\n", bounds[2]))\n')
        result = _execute_code(shifted, language="r")
        assert result["ran"] is True, result
        assert result["values"]["CI_LOWER"] == pytest.approx(7.075 + shift)
        assert result["values"]["CI_UPPER"] == pytest.approx(9.925 + shift)


def test_causalarima_template_runs_against_its_own_case_fixture():
    # CausalArima has no covariates, so the ARIMA case's CSV is just date,outcome --
    # the full Data Preparation block's ts_data construction (which selects
    # covariate1/covariate2) would crash on this fixture and isn't needed for this path.
    # Only the date-conversion fix line applies here; extract it literally.
    prep = _data_prep_block()
    date_fix_line = next(ln for ln in prep.splitlines() if "as.Date(df$date)" in ln)
    assert "df$date <- as.Date(df$date)" in date_fix_line, date_fix_line

    # Also extract the CI accessor block literally -- the point is to prove the
    # template's own code computes a real CI, not that a hand-written test script does.
    arima_block = _block_containing("CausalArima(")
    ci_lines = [ln for ln in arima_block.splitlines()
                if "avg_effect_boot" in ln or "avg_effect_ci" in ln]
    assert len(ci_lines) == 3, f"expected the 3 CI-accessor lines in the template: {ci_lines}"

    script = (
        f"{_preflight_block()}\n"
        f"{date_fix_line}\n"
        'intervention_date <- as.Date("2023-03-12")\n'
        f"{arima_block}\n"
        'stopifnot(identical(names(fitted_order), c("p", "d", "q")), !seasonal_fit)\n'
        'cat(sprintf("ESTIMATE:%f\\n", mean(ca_fit$causal.effect)))\n'
        'cat(sprintf("CI_LOWER:%f\\n", avg_effect_ci[1]))\n'
        'cat(sprintf("CI_UPPER:%f\\n", avg_effect_ci[2]))\n'
    )

    case = {"dataset": "evals/data/timeseries_causalarima_l3.csv",
            "language": "r", "requires": ["CausalArima"]}
    expected = {"true_effect": 4.0, "tolerance": 2.5,
                "must_include": ["pre_treatment", "confidence_interval"]}
    response = (f"```r\n{script}```\n\nChecked pre treatment fit and report a 95 percent "
                "confidence interval from the bootstrap distribution.")
    result = _score_layer3(response, expected, case)

    assert result["runs_without_error"] is True, result
    assert result["estimation_accurate"] is True, result

    # The must_include check above only proves the RESPONSE TEXT mentions a confidence
    # interval -- it says nothing about whether the CODE actually computed one. This is
    # the check that does: run the same script through _execute_code directly (the same
    # function _score_layer3 uses internally, but it doesn't surface `values` in its own
    # return) and confirm the template's own CI-accessor code printed two real, distinct
    # numbers that bracket the point estimate -- not just that some prose mentions a CI.
    exec_result = _execute_code(script, language="r",
                                 dataset_path=case["dataset"], requires=case["requires"])
    assert exec_result["ran"] is True, exec_result
    ci_lower = exec_result["values"].get("CI_LOWER")
    ci_upper = exec_result["values"].get("CI_UPPER")
    assert ci_lower is not None and ci_upper is not None, exec_result
    assert ci_lower < exec_result["estimate"] < ci_upper, (ci_lower, exec_result["estimate"], ci_upper)


def test_causalimpact_holdout_plot_keeps_dates_and_covers_both_series():
    block = _block_containing("CausalImpact(")
    holdout = block[block.index("held <-"):block.index("# Test one-step")]
    # Predictions outside the observed range must remain visible on the same dates.
    script = """
library(zoo)
dates <- as.Date("2022-01-01") + 0:4
pre <- zoo(cbind(response = 1:5, point.pred = c(1:3, -10, 20)), dates)
validation <- list(series = pre)
train <- 3
pdf(NULL)
""" + holdout + """
limits <- par("usr")
stopifnot(dev.cur() > 1, limits[1] <= as.numeric(dates[4]),
          limits[2] >= as.numeric(dates[5]), diff(limits[1:2]) < 2,
          limits[3] <= -10, limits[4] >= 20)
dev.off()
"""
    result = _execute_code(script, language="r")
    assert result["ran"], result


def test_causalimpact_placebo_rejects_nonfinite_bounds():
    block = _block_containing("CausalImpact(")
    guard = block[block.index("gap <-"):block.index("# Hold out")]
    script = ("placebo <- list(summary=data.frame(AbsEffect=0, "
              "AbsEffect.lower=-Inf, AbsEffect.upper=1))\n" + guard)
    result = _execute_code(script, language="r")
    assert not result["ran"] and "placebo" in result["error"], result


def test_causalimpact_controls_template_runs_against_its_own_case_fixture():
    import yaml

    prep = _data_prep_block()
    # Documented adaptation only: the template's placeholder covariate names for this
    # case's real column names. Same substitution SKILL.md already asks a model to make.
    prep = prep.replace("covariate1, covariate2", "control1, control2")
    prep = prep.replace(
        'intervention_date <- as.Date("2020-01-01")  # Set your intervention date',
        'intervention_date <- as.Date("2022-03-01")')
    prep = prep.replace(
        'pre.period  <- as.Date(c("2018-01-01", "2019-12-31"))',
        'pre.period  <- as.Date(c("2018-01-01", "2022-02-01"))')
    prep = prep.replace(
        'post.period <- as.Date(c("2020-01-01", "2021-12-31"))',
        'post.period <- as.Date(c("2022-03-01", "2024-08-01"))')

    impact_block = _block_containing("CausalImpact(")
    script = (
        f"suppressPackageStartupMessages({{\n{_preflight_block()}\n}})\n"
        f"{prep}\n"
        f"set.seed(123)\n{impact_block}\n"
        # The two stationarity tests are inconclusive here. Require corroborating checks.
        'stopifnot(adf_p >= 0.05, kpss_p >= 0.05, lb_p >= 0.05)\n'
        'stopifnot(length(innovations) <= 40, holdout_mape > 0, holdout_mape < 5)\n'
        'stopifnot(impact$summary$AbsEffect.lower[1] < impact$summary$AbsEffect[1],\n'
        '          impact$summary$AbsEffect[1] < impact$summary$AbsEffect.upper[1])\n'
        'cat(sprintf("ESTIMATE:%f\\n", impact$summary$AbsEffect[1]))\n'
    )

    case = yaml.safe_load((_REPO_ROOT / "evals/cases/layer3/timeseries_causalimpact_controls_r.yaml").read_text())
    assert case["dataset"] == "evals/data/timeseries_causalimpact_stable_l3.csv"
    stopped = _execute_code(
        script, language="r", dataset_path="evals/data/timeseries_causalimpact_controls_l3.csv")
    assert not stopped["ran"] and stopped["estimate"] is None, stopped
    assert "placebo" in stopped["error"], stopped

    result = _score_layer3(
        f"```r\n{script}```\n\nChecked pre treatment fit and CausalImpact reports a "
        "95 percent confidence interval around the absolute effect.",
        case["expected"], case)

    assert result["runs_without_error"] is True, result
    assert result["estimation_accurate"] is True, result
