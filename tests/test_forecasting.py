"""Forecast intervals and accuracy metrics."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from core import estimators, forecasting


@pytest.fixture
def data():
    rng = np.random.default_rng(2)
    e = rng.normal(size=(120, 2))
    y = np.zeros((120, 2))
    for t in range(1, 120):
        y[t] = 0.5 * y[t - 1] + e[t]
    return pd.DataFrame(y, columns=["a", "b"])


def test_ols_prediction_interval(data):
    new = pd.DataFrame({"b": [-1.0, 0.0, 2.0]})
    ours = forecasting.forecast_ols(estimators.ols(data, "a", ["b"]), new, 0.9)
    fit = sm.OLS(data.a, sm.add_constant(data[["b"]])).fit()
    ref = fit.get_prediction(sm.add_constant(new, has_constant="add")).summary_frame(alpha=0.1)
    np.testing.assert_allclose(ours["mean"], ref["mean"])
    np.testing.assert_allclose(ours["lower"], ref["obs_ci_lower"])
    np.testing.assert_allclose(ours["upper"], ref["obs_ci_upper"])


def test_time_series_intervals(data):
    arima = forecasting.forecast_ts(estimators.arima(data, "a"), steps=5)
    var = forecasting.forecast_ts(estimators.var(data, ["a", "b"]), steps=5)
    assert set(var) == {"a", "b"}
    for frame in (arima, *var.values()):
        assert len(frame) == 5
        assert (frame["lower"] < frame["mean"]).all()
        assert (frame["mean"] < frame["upper"]).all()


def test_metrics():
    m = forecasting.metrics([1, 2, 4], [1, 3, 3])
    assert m["rmse"] == pytest.approx(np.sqrt(2 / 3))
    assert m["mae"] == pytest.approx(2 / 3)
    assert m["mape"] == pytest.approx(25)
    assert m["theil_u"] == pytest.approx(np.sqrt(0.4))


def test_metrics_edge_cases():
    assert forecasting.metrics([0, 0], [1, 1])["mape"] is None
    with pytest.raises(ValueError):
        forecasting.metrics([1], [1, 2])