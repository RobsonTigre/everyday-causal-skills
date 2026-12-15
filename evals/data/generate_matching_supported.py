"""Simulate estimation examples separately from the original overlap diagnostics."""
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

data = Path(__file__).parent
rng = np.random.default_rng(2031)

# Distinct people share recorded baseline profiles. Allocate both arms in
# every profile before drawing independent outcome noise. Both effects are 3.
rows = []
for age, income, education in product(range(20, 61, 10), range(30000, 70001, 10000), range(1, 5)):
    logit = 0.03 * (age - 40) + 0.00002 * (income - 50000) + 0.3 * (education - 2)
    treated = round(5 / (1 + np.exp(-logit)))
    baseline = 20 + 0.5 * (age - 40) + 0.0003 * (income - 50000) + 2 * education
    for i in range(5):
        t = int(i < treated)
        rows.append((t, age, income, education, baseline + 3 * t + rng.normal(0, 5)))
rng.shuffle(rows)
ate = pd.DataFrame(rows, columns=["treatment", "age", "income", "education", "outcome"])
ate.insert(0, "id", np.arange(1, len(ate) + 1))
ate.round(2).to_csv(data / "matching_ate_supported.csv", index=False)

# Preserve the teaching case's 468 treated patients using largest remainders.
levels = np.linspace(-1.8, 1.8, 10)
profiles = np.array(list(product(levels, repeat=2)))
propensity = 1 / (1 + np.exp(-(profiles @ [0.5, 0.3])))
quota = 468 * propensity / propensity.sum()
counts = np.floor(quota).astype(int)
counts[np.argsort(counts - quota)[:468 - counts.sum()]] += 1
patients = []
for (x1, x2), treated in zip(profiles, counts, strict=True):
    for i in range(10):
        t = int(i < treated)
        patients.append((t, x1, x2, 10 + 2 * x1 + 1.5 * x2 + 3 * t + rng.normal(0, 2)))
rng.shuffle(patients)
att = pd.DataFrame(patients, columns=["treatment", "x1", "x2", "outcome"])
att.insert(0, "id", np.arange(1, len(att) + 1))
att.round(2).to_csv(data / "matching_att_supported.csv", index=False)
