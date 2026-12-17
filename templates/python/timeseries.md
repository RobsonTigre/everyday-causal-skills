# Time Series Causal Inference — Python Template

## Prerequisites

> Missing packages? See `references/preflight.md`: the snippet below only *detects* what's
> missing — then the agent offers to install it for you. Nothing is installed without your okay.

```python
# --- Preflight: detect missing packages (does NOT install) ---
import importlib.util

# import-name -> pip-name (they match unless noted). Needed regardless of which
# estimation method below you use (segmented regression needs nothing beyond this).
required = {
    "pandas": "pandas",
    "numpy": "numpy",
    "matplotlib": "matplotlib",
    "seaborn": "seaborn",
    "statsmodels": "statsmodels",
    "scipy": "scipy",
    "ruptures": "ruptures",
}
missing = [pip for mod, pip in required.items()
           if importlib.util.find_spec(mod) is None]
if missing:
    print("Missing Python packages:", ", ".join(missing))
    print("Install with: pip install " + " ".join(missing))
else:
    print("All required Python packages are installed.")

# Variant-only packages -- you need the ONE matching the method you actually use
# below, not both. Missing ones are noted, not blocked: don't offer to install a
# variant the user isn't using (see references/preflight.md, "Required vs optional").
optional = {
    "causalimpact": "pycausalimpact",  # needed only for CausalImpact (BSTS); NOT the `causalimpact` distribution
    "pycausalarima": "pycausalarima",  # needed only for CausalArima (ARIMA-based)
}
missing_optional = [pip for mod, pip in optional.items()
                     if importlib.util.find_spec(mod) is None]
if missing_optional:
    print("Optional packages not installed (only needed for the matching method):",
          ", ".join(missing_optional))
else:
    print("All optional time-series packages are installed.")

# Import
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
```

## Data Preparation

```python
# --- Load your data ---
# df should have columns: date, outcome
# For CausalImpact: also include control time series (covariates not affected by treatment)
# date: datetime index
# outcome: the response variable (e.g., sales, visits, metric of interest)

# Ensure date is datetime and set as index
df["date"] = pd.to_datetime(df["date"])
df = df.set_index("date").sort_index()

# Define pre- and post-intervention periods
pre_start = "2020-01-01"
pre_end = "2020-06-30"
post_start = "2020-07-01"
post_end = "2020-12-31"

pre_period = [pre_start, pre_end]
post_period = [post_start, post_end]

print(f"Pre-treatment:  {pre_start} to {pre_end} ({len(df[pre_start:pre_end])} obs)")
print(f"Post-treatment: {post_start} to {post_end} ({len(df[post_start:post_end])} obs)")
```

## Estimation — CausalArima (no controls)

For the placebo, use only untreated rows (`pre`) in date order. Choose the
training length `cut` in advance, matching the projection horizon when feasible.
Check the training innovations for independence and stable dispersion. Stop if
these assumptions fail or the package falls back to nonrecursive simulation.
PyCausalArima returns untreated paths, one per column. Average the gap within
each path before taking quantiles.

```python
from pycausalarima import CausalArima

placebo_fit = CausalArima(
    y=pre["outcome"].to_numpy(), dates=pre.index, intervention_date=pre.index[cut],
    auto=True, ic="aic", alpha=0.05, n_boot=2000,
)
placebo = placebo_fit.fit()
paths = placebo.boot.boot_distribution
held = pre["outcome"].iloc[cut:].to_numpy()
gaps = (held[:, None] - paths).mean(axis=0)
placebo_lower, placebo_upper = np.quantile(gaps, [0.025, 0.975])
print("Placebo average gap and 95% interval", placebo.norm.average[-1], placebo_lower, placebo_upper)
if not np.isfinite(gaps).all() or not placebo_lower <= 0 <= placebo_upper:
    raise ValueError("Unsupported projection: pre-treatment placebo failed")
```

Run this final fit only after pre-period diagnostics support projection.
Use the normal interval below only when the final fit supports Gaussian inference.

```python
from pycausalarima import CausalArima
import pandas as pd

dates = df.index
intervention_date = pd.Timestamp(post_start)

ca = CausalArima(
    y=df['outcome'].values,
    dates=dates,
    intervention_date=intervention_date,
    auto=True,           # auto-select ARIMA order
    ic='aic',            # information criterion
    alpha=0.05
)
result = ca.fit()

# Summary: point, cumulative, and temporal average causal effects
print(ca.summary())

# The last horizon covers the entire post-period. Use the standard error
# of that average under normal inference, not the last point's uncertainty.
avg_effect = result.norm.average[-1]
margin = 1.96 * result.norm.sd_average[-1]
lower, upper = avg_effect - margin, avg_effect + margin
print(f"Temporal average effect: {avg_effect:.3f} (95% CI {lower:.3f} to {upper:.3f})")
print(f"Average effect, two-sided p-value: {result.norm.pvalue_avg_bidirectional[-1]:.4f}")
```

## Estimation — CausalImpact

```python
# CausalImpact uses a Bayesian structural time series model
# Columns: outcome (first column), control series (remaining columns)
from causalimpact import CausalImpact

# data should be a DataFrame with outcome as first column, controls as additional columns
# Example: data = df[["outcome", "control1", "control2"]]
data = df[["outcome", "control1", "control2"]]

# Pre-specify a fake intervention within the pre-period (here after 60%).
pre = data.loc[pre_period[0]:pre_period[1]]
cut = int(0.6 * len(pre))
placebo = CausalImpact(pre, [pre.index[0], pre.index[cut - 1]], [pre.index[cut], pre.index[-1]])
gap = placebo.summary_data["average"]
if not gap["abs_effect_lower"] <= 0 <= gap["abs_effect_upper"]:
    raise ValueError("Unsupported projection: pre-treatment placebo failed")

# Hold out the last fifth. Set an acceptable error limit before looking at outcomes.
from statsmodels.stats.diagnostic import acorr_ljungbox
train = int(0.8 * len(pre))
max_mape = 5.0  # illustrative percentage for a positive outcome
validation = CausalImpact(pre, [pre.index[0], pre.index[train - 1]], [pre.index[train], pre.index[-1]])
actual = pre["outcome"].iloc[train:]
predicted = validation.inferences.loc[actual.index, "preds"]
holdout_mape = 100 * (1 - predicted / actual).abs().mean(skipna=False)

# One-step errors from training, excluding initialization, test remaining serial dependence.
innovations = validation.trained_model.filter_results.standardized_forecasts_error[0, 1:train]
lag = min(10, len(innovations) // 5)
lb_p = acorr_ljungbox(innovations, lags=[lag]).lb_pvalue.iloc[0]
print(f"Holdout MAPE: {holdout_mape:.2f}%, training Ljung-Box p: {lb_p:.4f}")
if not (holdout_mape <= max_mape and lb_p >= 0.05):
    raise ValueError("Unsupported projection: check forecast accuracy and training errors")

# Only now use the entire pre-period to estimate the average effect.
ci = CausalImpact(data, pre_period, post_period)

# Print the summary report
print(ci.summary())
print(ci.summary(output="report"))

# pycausalimpact provides interval bounds, no abs_effect_sd row.
point_effect = ci.summary_data["average"]["abs_effect"]
ci_lower = ci.summary_data["average"]["abs_effect_lower"]
ci_upper = ci.summary_data["average"]["abs_effect_upper"]
cum_effect = ci.summary_data["cumulative"]["abs_effect"]
p_value = ci.p_value  # public attribute; summary_data has no "p" row

print(f"\n=== Key Results ===")
print(f"Average causal effect: {point_effect:.4f}")
print(f"95% CI: [{ci_lower:.4f}, {ci_upper:.4f}]")
print(f"Cumulative effect: {cum_effect:.4f}")
print(f"Posterior tail-area prob (p): {p_value:.4f}")
```

## Monthly segmented regression with annual seasonality

For a descriptive supplement with consecutive monthly periods, use this
instead of the date-based preparation and daily example below. Set `onset`
to the first exposed period and `holdout_start` to the first validation
period. Require a clear break screen and assess concurrent events first.
Use this block only when independent monthly errors are justified by the
design. HC3 allows unequal variance but does not correct serial dependence.
Set `placebo_onset` in advance, leaving enough pre-intervention observations
on both sides to fit both trends. The placebo tests the same average
difference entirely before exposure. A warning calls for investigation,
even if it could arise by chance.

```python
import statsmodels.formula.api as smf
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import adfuller, kpss

monthly = df.sort_values("period").copy()
t = monthly["period"]
if not t.diff().iloc[1:].eq(1).all() or monthly["outcome"].isna().any():
    raise ValueError("Resolve missing or duplicate months and missing outcomes first.")
monthly["sine"] = np.sin(2 * np.pi * t / 12)
monthly["cosine"] = np.cos(2 * np.pi * t / 12)
trend = "outcome ~ period + sine + cosine"
train = smf.ols(trend, data=monthly[t < holdout_start]).fit()
holdout = monthly[(t >= holdout_start) & (t < onset)]
if holdout.empty or holdout.outcome.eq(0).any():
    raise ValueError("MAPE requires a nonempty holdout with nonzero outcomes.")
holdout_mape = 100 * (train.predict(holdout) / holdout.outcome - 1).abs().mean()
lb = acorr_ljungbox(train.resid, lags=[6, 12], return_df=True)
adf_p, kpss_p = adfuller(train.resid)[1], kpss(train.resid)[1]
print("Holdout MAPE (%)", holdout_mape, "Training residual ADF and KPSS", adf_p, kpss_p, lb)
if holdout_mape > 10 or (lb.lb_pvalue < 0.05).any() or adf_p >= 0.05 or kpss_p < 0.05:
    raise ValueError("Review unsupported or inconclusive pre-period diagnostics before estimation.")

def segmented_contrast(data, start):
    post = data.period >= start
    elapsed = (data.period - start).clip(lower=0)
    design = data.assign(post=post.astype(int), elapsed=elapsed)
    model = smf.ols(trend + " + post + elapsed", data=design).fit(
        cov_type="HC3", use_t=True)
    return model, model.t_test(f"post + {elapsed[post].mean()} * elapsed = 0")

_, placebo = segmented_contrast(monthly[t < onset], placebo_onset)
placebo_lower, placebo_upper = placebo.conf_int(alpha=0.05)[0]
print("Placebo difference and 95% interval", placebo.effect.item(), placebo_lower, placebo_upper)
if not placebo_lower <= 0 <= placebo_upper:
    raise ValueError("Investigate the pre-period placebo signal before estimation.")

fit, contrast = segmented_contrast(monthly, onset)
if (acorr_ljungbox(fit.resid, lags=[6, 12], return_df=True).lb_pvalue < 0.05).any():
    raise ValueError("Review serial dependence before reporting an HC3 interval.")
average = contrast.effect.item()
lower, upper = contrast.conf_int(alpha=0.05)[0]
print("Average descriptive difference and approximate 95% HC3 interval", average, lower, upper)
```

## Estimation — Segmented Regression (Interrupted Time Series, daily data)

```python
# Alternative: segmented regression / interrupted time series analysis
# Useful when no control series is available

df_its = df[["outcome"]].copy()
df_its = df_its.reset_index()
df_its["time"] = range(len(df_its))  # Linear time trend

# Intervention indicators
intervention_date = pd.Timestamp(post_start)
df_its["post"] = (df_its["date"] >= intervention_date).astype(int)
df_its["time_since"] = np.where(
    df_its["post"] == 1,
    (df_its["date"] - intervention_date).dt.days,
    0
)

# Segmented regression: outcome ~ time + post + time_since
its_model = smf.ols("outcome ~ time + post + time_since", data=df_its).fit(
    cov_type="HAC", cov_kwds={"maxlags": 4}  # Newey-West HAC standard errors
)
print("=== Segmented Regression (ITS) ===")
print(its_model.summary())

# Key coefficients:
# post = immediate level shift at intervention
# time_since = change in trend after intervention
level_shift = its_model.params["post"]
trend_change = its_model.params["time_since"]
print(f"\nImmediate level shift: {level_shift:.4f} (p = {its_model.pvalues['post']:.4f})")
print(f"Trend change: {trend_change:.4f} (p = {its_model.pvalues['time_since']:.4f})")
```

## Diagnostics — Residual Analysis

```python
# Check ITS model residuals for autocorrelation
residuals = its_model.resid

# Durbin-Watson near 2 = no autocorrelation. Far from 2 = CIs may be misleading
from statsmodels.stats.stattools import durbin_watson
dw = durbin_watson(residuals)
print(f"Durbin-Watson statistic: {dw:.4f} (values near 2.0 suggest no autocorrelation)")

# Ljung-Box test for autocorrelation at multiple lags
from statsmodels.stats.diagnostic import acorr_ljungbox
lb_test = acorr_ljungbox(residuals, lags=[4, 8, 12], return_df=True)
print("\n=== Ljung-Box Test ===")
print(lb_test)

# ACF/PACF of residuals
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
sm.graphics.tsa.plot_acf(residuals, ax=axes[0], lags=20, title="ACF of Residuals")
sm.graphics.tsa.plot_pacf(residuals, ax=axes[1], lags=20, title="PACF of Residuals")
plt.tight_layout()
plt.savefig("its_residual_diagnostics.png", dpi=150)
plt.show()
```

## Diagnostics — Pre-Intervention Fit

```python
# Descriptive ITS residuals cannot establish out-of-sample forecast accuracy.
pre_mask = df_its["date"] < intervention_date
pre_residuals = residuals[pre_mask]

print(f"Pre-intervention residual std: {pre_residuals.std():.4f}")
print(f"Pre-intervention residual mean: {pre_residuals.mean():.4f}")

# Normality test on pre-period residuals
shapiro_stat, shapiro_p = stats.shapiro(pre_residuals[:min(len(pre_residuals), 5000)])
print(f"Shapiro-Wilk normality test: W = {shapiro_stat:.4f}, p = {shapiro_p:.4f}")
```

## Results Table

```python
results_table = pd.DataFrame({
    "Method": ["CausalImpact (avg)", "CausalImpact (cum)", "ITS level shift", "ITS trend change"],
    "Estimate": [point_effect, cum_effect, level_shift, trend_change],
    "CI Lower": [ci_lower, np.nan, its_model.conf_int().loc["post", 0], its_model.conf_int().loc["time_since", 0]],
    "CI Upper": [ci_upper, np.nan, its_model.conf_int().loc["post", 1], its_model.conf_int().loc["time_since", 1]],
    "p-value": [p_value, np.nan, its_model.pvalues["post"], its_model.pvalues["time_since"]],
})
print("=== Results Summary ===")
print(results_table.to_string(index=False, float_format="%.4f"))
```

## Visualization

```python
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# ci.plot() takes only (panels, figsize) and always draws its own figure — it accepts
# no `ax`, so panels are rebuilt from ci.inferences to fit this 2x2 grid.
inf = ci.inferences
observed = ci.data.iloc[:, 0]          # outcome is the first column by convention

# --- Panel 1: observed vs. predicted counterfactual ---
ax = axes[0, 0]
ax.plot(observed.index, observed, color="black", linewidth=1.2, label="Observed")
ax.plot(inf.index, inf["preds"], color="steelblue", linestyle="--", linewidth=1.5,
        label="Counterfactual")
ax.fill_between(inf.index, inf["preds_lower"], inf["preds_upper"],
                color="steelblue", alpha=0.2, label="95% CI")
ax.axvline(pd.Timestamp(post_start), color="red", linestyle=":", linewidth=1.5)
ax.set_title("CausalImpact: Observed vs. Predicted")
ax.legend(fontsize=8)

# --- Panel 2: pointwise effect (observed minus counterfactual) ---
ax = axes[0, 1]
ax.plot(inf.index, inf["point_effects"], color="darkgreen", linewidth=1.2)
ax.fill_between(inf.index, inf["point_effects_lower"], inf["point_effects_upper"],
                color="darkgreen", alpha=0.2)
ax.axhline(0, color="gray", linestyle="-", linewidth=0.8)
ax.axvline(pd.Timestamp(post_start), color="red", linestyle=":", linewidth=1.5)
ax.set_title("CausalImpact: Pointwise Effect")

# --- Panel 3: ITS segmented regression ---
ax = axes[1, 0]
ax.scatter(df_its["date"], df_its["outcome"], s=8, alpha=0.5, color="gray", label="Observed")

# Fitted values
df_its["fitted"] = its_model.fittedvalues
pre_fit = df_its[df_its["post"] == 0]
post_fit = df_its[df_its["post"] == 1]
ax.plot(pre_fit["date"], pre_fit["fitted"], color="steelblue", linewidth=2, label="Pre-trend")
ax.plot(post_fit["date"], post_fit["fitted"], color="coral", linewidth=2, label="Post-trend")

# Counterfactual: extend pre-trend into post-period
df_its["counterfactual"] = its_model.params["Intercept"] + its_model.params["time"] * df_its["time"]
ax.plot(post_fit["date"], df_its.loc[df_its["post"] == 1, "counterfactual"],
        color="steelblue", linewidth=1.5, linestyle="--", label="Counterfactual")

ax.axvline(intervention_date, color="red", linestyle=":", linewidth=1, label="Intervention")
ax.set_xlabel("Date")
ax.set_ylabel("Outcome")
ax.set_title("Interrupted Time Series")
ax.legend(fontsize=8)
sns.despine(ax=ax)

# --- Panel 4: Pre/post distributions ---
ax = axes[1, 1]
pre_outcomes = df.loc[:pre_end, "outcome"]
post_outcomes = df.loc[post_start:, "outcome"]
ax.hist(pre_outcomes, bins=25, alpha=0.5, color="steelblue", density=True, label="Pre")
ax.hist(post_outcomes, bins=25, alpha=0.5, color="coral", density=True, label="Post")
ax.set_xlabel("Outcome")
ax.set_ylabel("Density")
ax.set_title("Outcome Distribution: Pre vs. Post")
ax.legend()
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig("timeseries_causal.png", dpi=150)
plt.show()
```
