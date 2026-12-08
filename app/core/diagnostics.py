"""Residual, collinearity and stationarity checks."""
import numpy as np
import pandas as pd


def _finite(values, minimum: int) -> np.ndarray:
    a = np.asarray(values, float)
    a = a[np.isfinite(a)]
    if len(a) < minimum:
        raise ValueError(f"Need at least {minimum} observations.")
    return a


def durbin_watson(resid) -> float:
    e = _finite(resid, 3)
    return float(np.sum(np.diff(e) ** 2) / np.sum(e ** 2)) if e.any() else float("nan")


def jarque_bera(resid) -> dict:
    """Asymptotic test; unreliable in small samples."""
    e = _finite(resid, 8)
    z = e - e.mean()
    m2 = np.mean(z ** 2)
    if m2 == 0:
        raise ValueError("Residuals do not vary.")
    stat = len(e) / 6 * ((np.mean(z ** 3) / m2 ** 1.5) ** 2
                         + (np.mean(z ** 4) / m2 ** 2 - 3) ** 2 / 4)
    return {"statistic": float(stat), "p_value": float(np.exp(-stat / 2))}


def breusch_pagan(result: dict) -> dict:
    """Needs statsmodels and an OLS result with an intercept."""
    from statsmodels.stats.diagnostic import het_breuschpagan
    lm, p, _, _ = het_breuschpagan(result["_resid"], result["_X"])
    return {"statistic": float(lm), "p_value": float(p)}


def vif(data: pd.DataFrame, cols: list[str]) -> dict:
    d = data[cols].dropna()
    if len(cols) < 2 or len(d) <= len(cols) or (d.std() == 0).any():
        raise ValueError("VIF needs 2+ varying columns and more rows than columns.")
    corr = np.corrcoef(d.to_numpy(float), rowvar=False)
    if np.linalg.matrix_rank(corr) < len(cols):
        return {c: float("inf") for c in cols}  # perfect collinearity
    return dict(zip(cols, np.diag(np.linalg.inv(corr)).tolist()))


def adf(series: pd.Series) -> dict:
    """Null hypothesis: unit root. Needs statsmodels."""
    from statsmodels.tsa.stattools import adfuller
    from .estimators import series_block
    s = series_block(series.to_frame("y"), ["y"])["y"]
    if len(s) < 15 or s.nunique() < 2:
        raise ValueError("ADF needs 15+ observations of a varying series.")
    stat, p, lags, n, crit, _ = adfuller(s, autolag="AIC")
    return {"statistic": float(stat), "p_value": float(p), "lags": lags,
            "nobs": n, "critical_values": crit}