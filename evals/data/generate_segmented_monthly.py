"""Reproduce the monthly estimation sample without inspecting post-period outcomes.

The original timeseries_causalimpact_l3.csv remains the early-warning example.
Use the same trend, seasonality, independent noise, onset and step size.
The middle-half bounds below are rounded quartiles of 10,000 simulations
with default_rng(20261216). Select on months 1–40 only, before program replay.
"""
from pathlib import Path

import numpy as np
import statsmodels.api as sm
from statsmodels.stats.diagnostic import acorr_ljungbox, breaks_cusumolsresid
from statsmodels.tsa.stattools import adfuller, kpss


def supported_preperiod(y, noise):
    period = np.arange(1, 41)
    angle = 2 * np.pi * period / 12
    x = np.column_stack([np.ones(40), period, np.sin(angle), np.cos(angle)])
    train = sm.OLS(y[:32], x[:32]).fit()
    mape = 100 * np.mean(abs(train.predict(x[32:]) / y[32:] - 1))
    if not (0.458 <= noise.std(ddof=1) <= 0.535 and 2.82 <= mape <= 4.18):
        return False

    # Fake onset after two full annual cycles, average over months 25–40.
    z = np.column_stack([x, period >= 25, np.maximum(period - 25, 0)])
    placebo = sm.OLS(y, z).fit(cov_type="HC3", use_t=True).t_test([0, 0, 0, 0, 1, 7.5])
    if not 0.112 <= abs(placebo.effect.item()) <= 0.414 or placebo.pvalue < 0.05:
        return False
    cusum_p = breaks_cusumolsresid(sm.OLS(y, x).fit().resid, ddof=4)[1]
    lb = acorr_ljungbox(train.resid, lags=[6, 12], return_df=True)
    return (cusum_p > 0.05 and (lb.lb_pvalue >= 0.05).all()
            and adfuller(train.resid)[1] < 0.05 and kpss(train.resid)[1] >= 0.05)


if __name__ == "__main__":
    rng = np.random.default_rng(20261218)
    t = np.arange(1, 61)
    baseline = np.linspace(10, 15, 60) + 1.5 * np.sin(2 * np.pi * (t - 1) / 12)
    for draw in range(1, 10001):
        noise = rng.normal(0, 0.5, 60)
        y = np.round(baseline + noise + 3 * (t >= 41), 3)
        if supported_preperiod(y[:40], noise[:40]):
            print("First eligible draw", draw)
            np.savetxt(Path(__file__).with_name("segmented_monthly_supported.csv"),
                       np.column_stack([t, y]), fmt="%d,%.3f", header="period,outcome", comments="")
            break
    else:
        raise RuntimeError("No eligible pre-period found.")
