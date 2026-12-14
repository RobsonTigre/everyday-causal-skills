# Run Rscript evals/data/generate_supplied_evidence.R from the repository root with grf 2.6.1.
d <- read.csv("evals/data/sc_poor_prefit.csv")
pre <- subset(d, period < 20)
gap <- with(pre, outcome[state=="A"]) - with(subset(pre, state!="A"), tapply(outcome, period, max))
stopifnot(length(gap)==19, all(gap>0))
print(c(range(gap), sqrt(mean(gap^2))))
# Month 20 is fixed by evals/data/generate_l2_data.py, before fitting.
ts <- subset(read.csv("evals/data/timeseries_structural_break.csv"), post==0)
stopifnot(identical(ts$time,1:36))
step <- lm(outcome ~ time + I(time>=20), data=ts)
print(summary(step)$coefficients)
print(confint(step))
# Synthetic example with R$100 incremental contribution per sales unit.
panel <- read.csv("evals/data/did_clean.csv")
tab <- with(panel, tapply(sales*100, list(store,post), mean))
changes <- tab[,2] - tab[,1]
treated <- with(panel, tapply(treated,store,unique)) == 1
fit <- t.test(changes[treated],changes[!treated])
print(c(diff=unname(fit$estimate[1]-fit$estimate[2]),fit$conf.int))
# Independent 50/50 randomization, 3,000 training and 2,000 untouched test observations.
library(grf)
print(packageVersion("grf"))
set.seed(42)
n <- 5000
age <- round(runif(n,18,70))
income <- rnorm(n, 50, 10)
mobile <- rbinom(n,1,0.5)
W <- rbinom(n,1,0.5)
Y <- 100 + 0.15*age + 0.3*income + W*(6 + 0.3*(income-50) + 4*mobile) + rnorm(n,0,7)
X <- cbind(age,income,mobile)
train <- 1:3000
test <- 3001:5000
forest <- function(trees) causal_forest(X[train,],Y[train],W[train],W.hat=rep(0.5,3000),num.trees=trees,honesty=TRUE,seed=42,num.threads=1)
quick <- forest(500)
print(best_linear_projection(quick,X[train,2:3]))
full <- forest(2000)
print(test_calibration(full))
print(best_linear_projection(full,X[train,2:3]))
print(cbind(colnames(X),variable_importance(full)))
ranked <- order(predict(full,X[test,])$predictions)
for (j in 1:5) {
 idx <- test[ranked[((j-1)*400+1):(j*400)]]
 t <- t.test(Y[idx][W[idx]==1],Y[idx][W[idx]==0])
 print(round(c(j,unname(t$estimate[1]-t$estimate[2]),t$conf.int),2))
}
