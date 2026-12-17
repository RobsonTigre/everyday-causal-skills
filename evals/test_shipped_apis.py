"""Guard tests for shipped Python APIs and real DAG identification.

The static checker guards **networkx `nx.*` attribute references only** (see
`_CHECKED`). Extending it to another library is a one-line addition to that map,
provided the library is a declared eval dependency so its absence cannot be confused
with a defect. The DoWhy integration test also exercises default causal identification
and its dependency-internal calls, which the static checker cannot inspect.

The parity gate executes `evals/parity/reference/*.py`, but it only *text-greps* the
templates — so nothing ever runs the code the plugin actually ships. That gap let
`nx.d_separated` survive in `templates/python/dag.md` and `references/assumptions/dag.md`
after networkx removed it in 3.5. Users who executed the d-separation sections on a
networkx where `d_separated` was unavailable got:

    AttributeError: module 'networkx' has no attribute 'd_separated'

The parity recipe carried the identical call (it mirrors the template), and its failure was
being swallowed as a "known disparity" because the dag baseline documented an unrelated
collider gap. Two independent gates, both blind to the same shipping defect.

This checks attribute references against the *installed* library rather than a hardcoded
blocklist, so the next deprecation is caught without anyone remembering to add it here.

Run: python3 -m pytest evals/test_shipped_apis.py   (from repo root)
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent

#: Import alias -> module name, for libraries whose attribute use we verify.
#: Only libraries that are a declared eval dependency belong here; anything else may
#: legitimately be absent from this environment.
_CHECKED = {"nx": "networkx"}

#: Attributes that are never module-level API (locals, shadowed names, etc.).
_IGNORE = {"__version__"}

_DIRS = ("templates", "references", "evals/parity/reference")


def _python_blocks(text: str) -> str:
    """Concatenate fenced python blocks; .py files are returned whole."""
    blocks = re.findall(r"```(?:python|py)\n(.*?)```", text, re.DOTALL)
    return "\n".join(blocks)


def _shipped_sources() -> list[tuple[Path, str]]:
    out: list[tuple[Path, str]] = []
    for rel in _DIRS:
        root = _REPO_ROOT / rel
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if path.suffix == ".md":
                code = _python_blocks(path.read_text())
            elif path.suffix == ".py":
                code = path.read_text()
            else:
                continue
            if code.strip():
                out.append((path, code))
    return out


def _referenced_attrs(code: str, alias: str) -> set[str]:
    """`alias.attr` occurrences that the code actually depends on existing.

    Two exclusions:
      - assignment targets (`alias.attr = ...`), which define rather than call;
      - the version-tolerant binding idiom, whose whole purpose is to name an attribute
        that may be absent:
            d_separated = getattr(nx, "is_d_separator", None) or nx.d_separated
        Flagging that line would punish the correct fix for the very bug this guards.
    """
    found = set()
    for m in re.finditer(rf"\b{re.escape(alias)}\.([A-Za-z_][A-Za-z0-9_]*)", code):
        attr = m.group(1)
        line_start = code.rfind("\n", 0, m.start()) + 1
        line_end = code.find("\n", m.end())
        line = code[line_start:line_end if line_end != -1 else len(code)]
        if "getattr(" in line:
            continue
        tail = code[m.end():m.end() + 40]
        if re.match(r"\s*=(?!=)", tail):  # assignment target, not a call
            continue
        found.add(attr)
    return found - _IGNORE


@pytest.mark.parametrize("alias,module_name", sorted(_CHECKED.items()))
def test_shipped_code_only_calls_existing_apis(alias, module_name):
    module = pytest.importorskip(module_name)

    missing: list[str] = []
    for path, code in _shipped_sources():
        for attr in sorted(_referenced_attrs(code, alias)):
            if not hasattr(module, attr):
                rel = path.relative_to(_REPO_ROOT)
                missing.append(f"{rel}: {alias}.{attr}")

    assert not missing, (
        f"shipped code calls {module_name} attributes that do not exist in the installed "
        f"version ({getattr(module, '__version__', '?')}):\n  " + "\n  ".join(missing)
        + "\n\nUse a version-tolerant binding rather than a bare rename, e.g.\n"
          '  d_separated = getattr(nx, "is_d_separator", None) or nx.d_separated')


def test_the_d_separated_migration_stayed_migrated():
    """The specific regression this file was written for: a bare `nx.d_separated` call
    (as opposed to the compatibility binding) must not come back."""
    offenders = []
    for path, code in _shipped_sources():
        for line_no, line in enumerate(code.splitlines(), 1):
            if "nx.d_separated" in line and "getattr(" not in line:
                offenders.append(f"{path.relative_to(_REPO_ROOT)}:{line_no}: {line.strip()}")
    assert not offenders, (
        "bare nx.d_separated calls found; networkx removed it in 3.5:\n  "
        + "\n  ".join(offenders))


def test_dowhy_identifies_observed_confounder_adjustment():
    """Default causal identification must work with the installed dependency pair."""
    dowhy = pytest.importorskip("dowhy")
    pd = pytest.importorskip("pandas")
    data = pd.DataFrame({"Z": [0, 0, 1, 1], "A": [0, 1, 0, 1], "B": [0, 1, 1, 2]})
    model = dowhy.CausalModel(
        data=data, treatment="A", outcome="B",
        graph="digraph { Z -> A; Z -> B; A -> B; }",
    )

    identified = model.identify_effect()

    assert set(identified.get_backdoor_variables()) == {"Z"}


def test_hte_r_shared_fits_use_the_design_propensity():
    source = (_REPO_ROOT / "templates/r/hte.md").read_text()
    for fit in ("cf_quick", "cf_rank", "cf_eval", "cf_check"):
        call = re.search(rf"{fit}\s*<- causal_forest\((.*?)\)", source, re.DOTALL)
        assert call and "W.hat = propensity" in call.group(1)


def test_hte_binary_treatment_and_optional_controls():
    template = _python_blocks((_REPO_ROOT / "templates/python/hte.md").read_text())
    checks = _python_blocks((_REPO_ROOT / "references/assumptions/hte.md").read_text())
    for source in (template, checks):
        assert source.count("discrete_treatment=True") == source.count("model_t=") > 0
    assert "W=W[:, :2]" not in checks
    assert "predict_proba(W[mask])" not in checks
    assert "np.column_stack((X, W))" in checks


def test_hte_equal_randomization_is_fixed_across_training_folds():
    from sklearn.dummy import DummyClassifier

    for name in ("templates/python/hte.md", "evals/parity/reference/hte.py"):
        source = (_REPO_ROOT / name).read_text()
        strategies = re.findall(r'DummyClassifier\(strategy="(\w+)"\)', source)
        assert strategies
        for strategy in strategies:
            model = DummyClassifier(strategy=strategy).fit([[0], [1], [2]], [0, 1, 1])
            assert model.predict_proba([[3]])[0, 1] == 0.50


@pytest.mark.parametrize("cut", [40, 42])
def test_python_causalarima_placebo_bootstrap(cut):
    import numpy as np
    import pandas as pd
    from scipy.stats import shapiro

    template = (_REPO_ROOT / "templates/python/timeseries.md").read_text()
    blocks = re.findall(r"```python\n(.*?)```", template, re.S)
    block = next((b for b in blocks if "placebo.boot.boot_distribution" in b), None)
    assert block, "Missing Python CausalArima placebo interval"
    pre = pd.read_csv(_REPO_ROOT / "evals/data/timeseries_causalarima_l3.csv",
                      parse_dates=["date"], index_col="date").iloc[:70].copy()
    scope = {"pre": pre, "cut": cut, "np": np}
    exec(block, scope)
    errors = scope["placebo_fit"].model_.arima_res_.standardized_forecasts_error[0, 1:]
    assert shapiro(errors).pvalue < 0.05
    paths = scope["placebo"].boot.boot_distribution
    gaps = pre.outcome.iloc[cut:].mean() - paths.mean(axis=0)
    assert [scope["placebo_lower"], scope["placebo_upper"]] == pytest.approx(
        np.quantile(gaps, [0.025, 0.975]))

    pre.loc[pre.index[cut:], "outcome"] += 10
    with pytest.raises(ValueError, match="placebo"):
        exec(block, scope)


def test_python_causalarima_reports_one_average_and_its_interval():
    import pandas as pd

    template = (_REPO_ROOT / "templates/python/timeseries.md").read_text()
    blocks = re.findall(r"```python\n(.*?)```", template, re.S)
    prep = next(b for b in blocks if "set_index(" in b)
    estimator = next(b for b in blocks if "avg_effect = result.norm.average" in b)
    data = pd.read_csv(_REPO_ROOT / "evals/data/timeseries_causalarima_l3.csv")
    scope = {"df": data, "pd": pd}
    exec(prep, scope)
    scope["post_start"] = "2023-03-12"
    exec(estimator, scope)
    effects = scope["result"].causal_effect
    assert len(effects) == 30
    assert scope["avg_effect"] == pytest.approx(effects.mean())
    assert scope["lower"] < scope["avg_effect"] < scope["upper"]


def test_python_causalimpact_fits_both_controls_and_returns_average_interval():
    import pandas as pd
    import yaml

    case = yaml.safe_load((_REPO_ROOT / "evals/cases/layer3/timeseries_causalimpact_controls.yaml").read_text())
    template = (_REPO_ROOT / "templates/python/timeseries.md").read_text()
    block = next(b for b in re.findall(r"```python\n(.*?)```", template, re.S)
                 if "from causalimpact import CausalImpact" in b)
    data = pd.read_csv(_REPO_ROOT / case["dataset"],
                       parse_dates=["date"], index_col="date")
    # A false effect in months 31–50 must stop projection before the real intervention.
    original = pd.read_csv(_REPO_ROOT / "evals/data/timeseries_causalimpact_controls_l3.csv",
                           parse_dates=["date"], index_col="date")
    scope = {"df": original, "pre_period": [original.index[0], original.index[49]],
             "post_period": [original.index[50], original.index[-1]]}
    with pytest.raises(ValueError, match="placebo"):
        exec(block, scope)
    assert "ci" not in scope

    scope["df"] = data
    exec(block, scope)
    assert len(scope["innovations"]) <= 40
    assert 0 < scope["holdout_mape"] < 5
    expected = case["expected"]
    assert scope["point_effect"] == pytest.approx(expected["true_effect"], abs=expected["tolerance"])
    assert scope["ci_lower"] < scope["point_effect"] < scope["ci_upper"]
