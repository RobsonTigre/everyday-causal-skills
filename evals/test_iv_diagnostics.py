"""Run shipped IV diagnostics where strong controls can hide a weak instrument."""
import csv
import math
import re
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "parity"))
from run_parity import run_recipe

ROOT = Path(__file__).resolve().parents[1]


def _block(path, heading, language):
    text = (ROOT / path).read_text().split(heading, 1)[1]
    return re.search(rf"```{language}\n(.*?)```", text, re.DOTALL)[1]


def _weak_instrument_data(path):
    # Orthogonal Fourier columns: partial F = (400 - 4) * 0.01**2 = 0.0396,
    # while the strong controls make the whole-model F exceed 100,000.
    with path.open("w") as stream:
        writer = csv.writer(stream)
        writer.writerow(["outcome", "treatment", "instrument", "X1", "X2"])
        for i in range(400):
            angle = 2 * math.pi * i / 400
            z, x1, x2 = math.cos(angle), math.sin(angle), math.cos(2 * angle)
            treatment = 30 * x1 + 20 * x2 + 0.01 * z + math.sin(2 * angle)
            writer.writerow([2 * treatment + x1 + math.cos(3 * angle),
                             treatment, z, x1, x2])


@pytest.mark.parametrize("path,heading", [
    ("skills/causal-iv/SKILL.md", "**IV estimation (Python)**"),
    ("references/assumptions/iv.md", "Python:"),
])
def test_python_diagnostic_tests_excluded_instrument(tmp_path, path, heading):
    fixture = tmp_path / "weak.csv"
    _weak_instrument_data(fixture)
    code = _block(path, heading, "python")
    if path.startswith("references/"):
        code = code.split("# Manual first stage", 1)[1]
        code = code.replace("endogenous_treatment", "treatment")
        code = code.replace("exogenous_controls", "X1 + X2")
    recipe = tmp_path / "inline.py"
    recipe.write_text(code + '\nprint(f"WHOLE_MODEL_F:{first_stage.fvalue}")\n')
    result = run_recipe(str(recipe), str(fixture), "python", requires=["linearmodels"])
    assert result["ran"], result
    reported = float(re.search(r"^(?:First-stage )?F-statistic:\s*([\d.eE+-]+)",
                               result["stdout"], re.MULTILINE)[1])
    whole = float(re.search(r"WHOLE_MODEL_F:([\d.eE+-]+)", result["stdout"])[1])
    assert whole > 100000
    assert reported == pytest.approx(0.0396, abs=0.005), result["stdout"]


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="Rscript not available")
def test_inline_r_diagnostic_uses_fitted_iv_model(tmp_path):
    fixture = tmp_path / "weak.csv"
    _weak_instrument_data(fixture)
    code = _block("skills/causal-iv/SKILL.md", "**IV estimation (R — fixest)**", "r")
    # Execute the literal diagnostic/estimation section; the comparison table is separate.
    code = code[code.index("# First stage"):].split("# Naive OLS", 1)[0]
    recipe = tmp_path / "inline.R"
    recipe.write_text("library(fixest)\n" + code)
    result = run_recipe(str(recipe), str(fixture), "r", requires=["fixest"])
    assert result["ran"], result
    reported = float(re.search(r"First-stage F-statistic:\s*([\d.eE+-]+)",
                               result["stdout"])[1])
    assert reported == pytest.approx(0.0396, abs=0.0001), result["stdout"]


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="Rscript not available")
def test_manual_r_diagnostic_tests_excluded_instrument(tmp_path):
    fixture = tmp_path / "weak.csv"
    _weak_instrument_data(fixture)
    code = _block("references/assumptions/iv.md", "R:", "r")
    code = code.split("# Alternative: manual first stage", 1)[1]
    code = code.replace("endogenous_treatment", "treatment")
    code = code.replace("exogenous_controls", "X1 + X2")
    recipe = tmp_path / "manual.R"
    recipe.write_text("library(fixest)\ndf$cluster_var <- seq_len(nrow(df))\n" + code)
    result = run_recipe(str(recipe), str(fixture), "r", requires=["fixest"])
    assert result["ran"], result
    reported = float(re.search(r"First-stage F:\s*([\d.eE+-]+)", result["stdout"])[1])
    assert 0 < reported < 1, result["stdout"]
