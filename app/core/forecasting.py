"""Point forecasts, intervals and accuracy metrics."""
from statistics import NormalDist
import numpy as np
import pandas as pd
from .estimators import design


def _frame(mean, low, high, index=None) -> pd.DataFrame:
    return pd.DataFrame({"mean": np.asarray(mean), "lower": np.asarray(low),
                         "upper": np.asarray(high)}, index=index)


def forecast_ols(result: dict, new: pd.DataFrame | None = None,
                 level: float = 0.95) -> pd.DataFrame:
    """Prediction intervals. new=None gives in-sample fitted values."""
    if result["model"] != "OLS" or not 0 < level < 1:
        raise ValueError("Needs an OLS result and 0 < level < 1.")
    X = result["_X"] if new is None else design(new, result["_x"], "const" in result["_X"])
    if X.empty or X.isna().any().any():
        raise ValueError("Future regressors must be present and complete.")
    A = X.to_numpy(float)
    q, df = 0.5 + level / 2, result["nobs"] - A.shape[1]
    try:
        from scipy.stats import t
        crit = t.ppf(q, df)
    except ImportError:  # normal approximation, narrower in small samples
        crit = NormalDist().inv_cdf(q)
    mean = A @ result["_beta"]
    leverage = np.einsum("ij,jk,ik->i", A, result["_inv"], A)
    half = crit * np.sqrt(result["_s2"] * (1 + leverage))
    return _frame(mean, mean - half, mean + half, X.index)


def forecast_ts(result: dict, steps: int = 8, level: float = 0.95):
    """ARIMA returns a DataFrame; VAR returns {variable: DataFrame}."""
    if steps < 1 or not 0 < level < 1:
        raise ValueError("Need steps >= 1 and 0 < level < 1.")
    model = result.get("_model")
    if result["model"] == "ARIMA":
        f = model.get_forecast(steps)
        ci = f.conf_int(alpha=1 - level)
        return _frame(f.predicted_mean, ci.iloc[:, 0], ci.iloc[:, 1])
    if result["model"] == "VAR":
        data = result["_data"]
        mean, low, high = model.forecast_interval(
            data.to_numpy()[-result["lags"]:], steps, alpha=1 - level)
        return {c: _frame(mean[:, i], low[:, i], high[:, i])
                for i, c in enumerate(data.columns)}
    raise ValueError("Needs an ARIMA or VAR result.")


def in_sample_ts(result: dict):
    """One-step fitted values (point only). Early values may be poor."""
    return result["_model"].fittedvalues


def metrics(actual, predicted) -> dict:
    """RMSE, MAE, MAPE (%) and Theil's U2 against a no-change forecast."""
    a, f = np.asarray(actual, float), np.asarray(predicted, float)
    if a.shape != f.shape or a.ndim != 1:
        raise ValueError("Inputs must be 1-D and the same length.")
    ok = np.isfinite(a) & np.isfinite(f)
    if not ok.any():
        raise ValueError("No paired observations.")
    e = a[ok] - f[ok]
    nz = a[ok] != 0
    pair = ok[1:] & np.isfinite(a[:-1])
    naive = np.sum((a[1:][pair] - a[:-1][pair]) ** 2)
    model = np.sum((a[1:][pair] - f[1:][pair]) ** 2)
    return {"rmse": float(np.sqrt(np.mean(e ** 2))), "mae": float(np.mean(np.abs(e))),
            "mape": float(100 * np.mean(np.abs(e[nz] / a[ok][nz]))) if nz.any() else None,
            "theil_u": float(np.sqrt(model / naive)) if naive > 0 else None}