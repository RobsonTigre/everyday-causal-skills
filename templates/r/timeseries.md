# Time Series Causal Inference — R Template

## Prerequisites

> Missing packages? See `references/preflight.md`: the snippet below only *detects* what's
> missing — then the agent offers to install it for you. Nothing is installed without your okay.

```r
# --- Preflight: detect missing packages (does NOT install) ---
required <- c("CausalImpact", "CausalArima", "forecast", "zoo", "strucchange", "tseries", "modelsummary", "tidyverse")
missing  <- required[!vapply(required, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing) > 0) {
  cat("Missing R packages:", paste(missing, collapse = ", "), "\n")
  cat('Install with: install.packages(c(',
      paste0('"', missing, '"', collapse = ", "), "))\n", sep = "")
} else {
  cat("All required R packages are installed.\n")
}

# Load
library(tidyverse)
library(CausalImpact)
library(CausalArima)
library(zoo)
library(modelsummary)
```

## Data Preparation
```r
# df: time series data frame with columns: date, outcome, (optional) covariates
# intervention_date: date when the intervention/treatment occurred

df$date <- as.Date(df$date)  # CausalArima below needs a real Date vector, not a string
intervention_date <- as.Date("2020-01-01")  # Set your intervention date

# Define pre and post periods
pre.period  <- as.Date(c("2018-01-01", "2019-12-31"))
post.period <- as.Date(c("2020-01-01", "2021-12-31"))

# Convert to zoo object (required by CausalImpact)
# Column 1 = outcome, remaining columns = covariates (controls)
ts_data <- df %>%
  arrange(date) %>%
  select(date, outcome, covariate1, covariate2) %>%
  read.zoo(index.column = "date")

# Quick visualization of the time series
autoplot(ts_data[, "outcome"]) +
  geom_vline(xintercept = as.numeric(intervention_date),
             linetype = "dashed", color = "red") +
  labs(title = "Outcome Time Series", x = "Date", y = "Outcome") +
  theme_minimal()
```

## Estimation — CausalImpact (Bayesian Structural Time Series)
```r
# CausalImpact builds a counterfactual using pre-period data and covariates
# The covariates should NOT be affected by the intervention
model.args <- list(niter = 1000, nseasons = 1)  # adapt to a known seasonal cycle
# Pre-specify a fake intervention within the pre-period (here after 60%).
pre <- window(ts_data, start = pre.period[1], end = pre.period[2])
cut <- floor(0.6 * nrow(pre))
placebo <- CausalImpact(pre, index(pre)[c(1, cut)], index(pre)[c(cut + 1, nrow(pre))],
                       model.args = model.args)
gap <- placebo$summary[1, ]
placebo_values <- c(gap$AbsEffect, gap$AbsEffect.lower, gap$AbsEffect.upper)
if (length(placebo_values) != 3L || !all(is.finite(placebo_values))) {
  stop("Unsupported projection: invalid placebo estimate or interval")
}
if (gap$AbsEffect.lower > 0 || gap$AbsEffect.upper < 0) {
  stop("Unsupported projection: pre-treatment placebo failed")
}

# Hold out the last fifth. Set an acceptable error limit before looking at outcomes.
train <- floor(0.8 * nrow(pre))
max_mape <- 5  # illustrative percentage for a positive outcome
validation <- CausalImpact(pre, index(pre)[c(1, train)], index(pre)[c(train + 1, nrow(pre))],
                           model.args = model.args)
held <- validation$series[(train + 1):nrow(pre), ]
observed <- as.numeric(held[, "response"])
predicted <- as.numeric(held[, "point.pred"])
holdout_mape <- 100 * mean(abs(1 - predicted / observed))

# The two zoo columns share dates. Combine only their numeric values for limits.
plot(index(held), observed, type = "o", ylim = range(observed, predicted),
     xlab = "Date", ylab = "Outcome", main = "Holdout: observed and predicted")
lines(index(held), predicted, type = "o", col = "steelblue", lty = 2)
legend("topleft", c("Observed", "Predicted"), col = c("black", "steelblue"),
       lty = 1:2, bty = "n")

# Test one-step training errors after burn-in, excluding the first observation.
errors <- validation$model$bsts.model$one.step.prediction.errors
burn <- floor(0.1 * nrow(errors))
innovations <- colMeans(errors[(burn + 1):nrow(errors), 2:train, drop = FALSE])
lag <- min(10, floor(length(innovations) / 5))
lb_p <- Box.test(innovations, lag = lag, type = "Ljung-Box")$p.value
adf_p <- tseries::adf.test(innovations)$p.value
kpss_p <- tseries::kpss.test(innovations, null = "Level")$p.value
cat("Holdout MAPE (%):", holdout_mape, "training Ljung-Box p:", lb_p, "\n")
cat("Training ADF p:", adf_p, "KPSS p:", kpss_p, "\n")
if (holdout_mape > max_mape || lb_p < 0.05 || kpss_p < 0.05) {
  stop("Unsupported projection: check forecast accuracy and training errors")
}
if (adf_p >= 0.05) {
  # Joint non-rejection is inconclusive. Never require ADF rejection alone.
  message("Inconclusive unit-root screen. The local-level model also passed ",
          "the placebo, holdout and innovation checks. Stop if instability remains unresolved.")
}

# Only now use the entire pre-period to estimate the average effect.
impact <- CausalImpact(
  data        = ts_data,
  pre.period  = pre.period,
  post.period = post.period,
  model.args  = model.args
)

# Summary of causal effect
summary(impact)

# Detailed report with posterior inference
summary(impact, "report")
```

## Estimation — Without Covariates
```r
# If no control series available, CausalImpact uses a local level model
ts_outcome <- df %>%
  arrange(date) %>%
  select(date, outcome) %>%
  read.zoo(index.column = "date")

impact_nocov <- CausalImpact(
  data        = ts_outcome,
  pre.period  = pre.period,
  post.period = post.period
)

summary(impact_nocov)
```

## Estimation — CausalArima (Alternative)
```r
# CausalArima uses ARIMA models for the counterfactual
# Useful when you want explicit ARIMA order control

# Prepare numeric vectors
y_pre  <- df %>% filter(date < intervention_date) %>% pull(outcome)
y_post <- df %>% filter(date >= intervention_date) %>% pull(outcome)

# Fit CausalArima
ca_fit <- CausalArima(
  y       = c(y_pre, y_post),
  auto    = TRUE,                    # auto-select ARIMA order
  dates   = df$date,
  int.date = intervention_date,
  nboot   = 1000                     # bootstrap iterations for inference
)

# A nonseasonal fit returns only p, d, q. Check the order names before
# interpreting seasonal terms or choosing residual test degrees of freedom.
fitted_order <- forecast::arimaorder(ca_fit$model)
seasonal_fit <- "Frequency" %in% names(fitted_order)
print(fitted_order)
summary(ca_fit)

# Extract the numeric temporal average effect for programmatic use (summary() above
# prints a human-readable table; the fitted object holds the per-period effect vector)
cat("Temporal average causal effect:", mean(ca_fit$causal.effect), "\n")

# Basic bootstrap CI: Algorithm S1.1 simulates estimation errors, not outcome levels.
# The current API stores these as boot$effect [n_post_periods, nboot]. Average each
# error path, then subtract it from the estimated temporal average effect.
avg_effect_boot <- mean(ca_fit$causal.effect) - colMeans(ca_fit$boot$effect)
avg_effect_ci <- quantile(avg_effect_boot, c(0.025, 0.975))
cat("95% CI for temporal average effect:", avg_effect_ci, "\n")
```

## Diagnostics
```r
# --- CausalImpact: residual diagnostics ---
# Plot shows: original, pointwise effect, cumulative effect
plot(impact)

# --- CausalArima: model diagnostics ---
# Residual autocorrelation inflates confidence — CIs may be too narrow
if (exists("ca_fit")) {
  plot(ca_fit)
}

# --- Posterior tail-area probability ---
# This model-based tail area cannot establish causation.
cat("Posterior tail-area probability:", impact$summary$p[1], "\n")
```

## Results Table
```r
# Extract key results into a summary table
ci_summary <- tibble(
  Metric = c(
    "Average causal effect (pointwise)",
    "Cumulative causal effect",
    "Relative effect (%)",
    "Posterior tail-area p-value"
  ),
  Estimate = c(
    impact$summary$AbsEffect[1],
    impact$summary$AbsEffect[2],
    impact$summary$RelEffect[1] * 100,
    impact$summary$p[1]
  ),
  CI_Lower = c(
    impact$summary$AbsEffect.lower[1],
    impact$summary$AbsEffect.lower[2],
    impact$summary$RelEffect.lower[1] * 100,
    NA
  ),
  CI_Upper = c(
    impact$summary$AbsEffect.upper[1],
    impact$summary$AbsEffect.upper[2],
    impact$summary$RelEffect.upper[1] * 100,
    NA
  )
)

knitr::kable(ci_summary, digits = 3, caption = "Causal Impact Summary")
```

## Visualization
```r
# --- Full CausalImpact plot (3 panels) ---
plot(impact) +
  theme_minimal()
```
