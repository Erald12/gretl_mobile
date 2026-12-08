"""Compare the NumPy estimators with statsmodels."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from statsmodels.stats.stattools import durbin_watson

from core import diagnostics, estimators
from core.script_runner import ScriptError, ScriptRunner


@pytest.fixture
def data():
    rng = np.random.default_rng(1)
    d = pd.DataFrame({"x": rng.normal(size=60), "z": rng.normal(size=60)})
    d["y"] = 1 + 2 * d.x - 0.5 * d.z + rng.normal(size=60)
    d["w"] = rng.uniform(0.5, 2, size=60)
    return d


def close(ours: dict, theirs):
    for name, value in ours.items():
        assert value == pytest.approx(theirs[name], rel=1e-7, abs=1e-10)


def test_ols_matches_statsmodels(data):
    ours = estimators.ols(data, "y", ["x", "z"])
    ref = sm.OLS(data.y, sm.add_constant(data[["x", "z"]])).fit()
    close(ours["params"], ref.params)
    close(ours["std_errors"], ref.bse)
    close(ours["p_values"], ref.pvalues)
    assert ours["r_squared"] == pytest.approx(ref.rsquared)
    assert diagnostics.durbin_watson(ours["_resid"]) == pytest.approx(durbin_watson(ref.resid))


def test_wls_matches_statsmodels(data):
    ours = estimators.wls(data, "y", ["x"], "w")
    ref = sm.WLS(data.y, sm.add_constant(data[["x"]]), weights=data.w).fit()
    close(ours["params"], ref.params)
    close(ours["std_errors"], ref.bse)


def test_ridge_and_iv_reduce_to_ols(data):
    ref = estimators.ols(data, "y", ["x"])["params"]
    close(estimators.ridge(data, "y", ["x"], alpha=0)["params"], ref)
    close(estimators.iv(data, "y", [], ["x"], ["x"])["params"], ref)


def test_vif(data):
    r = data.x.corr(data.z)
    assert diagnostics.vif(data, ["x", "z"])["x"] == pytest.approx(1 / (1 - r ** 2))


def test_bad_inputs(data):
    with pytest.raises(ValueError):
        estimators.ols(data.head(2), "y", ["x"])
    with pytest.raises(ValueError):
        estimators.ols(data.assign(c=2 * data.x), "y", ["x", "c"])
    gap = data.copy()
    gap.loc[10, "y"] = np.nan
    assert estimators.ols(gap, "y", ["x"])["nobs"] == 59
    with pytest.raises(ValueError):
        estimators.series_block(gap, ["y"])


def test_script_runner(data):
    runner = ScriptRunner(data)
    out = runner.run("series v = x * 2\nols y const v")
    assert out[-1][1]["nobs"] == 60
    with pytest.raises(ScriptError, match="Line 1"):
        runner.run("series bad = __import__('os')")