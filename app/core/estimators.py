"""Estimators returning summary dictionaries ('_' keys are internal)."""
from statistics import NormalDist
import numpy as np
import pandas as pd


def design(data: pd.DataFrame, x: list[str], const: bool = True) -> pd.DataFrame:
    X = data[x].astype(float)
    if const:
        X = X.copy()
        X.insert(0, "const", 1.0)
    return X


def _clean(data, cols):
    d = data[list(dict.fromkeys(cols))].replace([np.inf, -np.inf], np.nan).dropna()
    if d.empty:
        raise ValueError("No complete observations.")
    return d


def p_value(t: float, df: int) -> float:
    try:
        from scipy.stats import t as student
        return float(2 * student.sf(abs(t), df))
    except ImportError:  # normal approximation
        return 2 * (1 - NormalDist().cdf(abs(t)))


def _linear(y, X, Z=None, kind="OLS") -> dict:
    """Least squares, or 2SLS when instruments Z are given."""
    n, k = X.shape
    if n <= k:
        raise ValueError(f"Need more than {k} observations; have {n}.")
    A, W = X.to_numpy(float), y.to_numpy(float)
    if np.linalg.matrix_rank(A) < k:
        raise ValueError("Regressors are perfectly collinear.")
    H = A
    if Z is not None:
        Q = Z.to_numpy(float)
        H = Q @ np.linalg.lstsq(Q, A, rcond=None)[0]
        if np.linalg.matrix_rank(H) < k:
            raise ValueError("Instruments do not identify the model.")
    beta = np.linalg.lstsq(H, W, rcond=None)[0]
    resid = W - A @ beta
    s2 = float(resid @ resid) / (n - k)
    inv = np.linalg.pinv(H.T @ H)
    se = np.sqrt(np.diag(s2 * inv))
    tss = float(((W - W.mean()) ** 2).sum()) if "const" in X else float(W @ W)
    t = [b / e if e > 0 else np.nan for b, e in zip(beta, se)]
    return {
        "model": kind, "nobs": n,
        "params": dict(zip(X.columns, beta.tolist())),
        "std_errors": dict(zip(X.columns, se.tolist())),
        "p_values": {c: p_value(v, n - k) for c, v in zip(X.columns, t)},
        "r_squared": 1 - float(resid @ resid) / tss if tss else None,
        "_resid": pd.Series(resid, y.index), "_fitted": pd.Series(A @ beta, y.index),
        "_X": X, "_s2": s2, "_inv": inv, "_beta": beta,
    }


def ols(data, y: str, x: list[str], const: bool = True) -> dict:
    d = _clean(data, [y, *x])
    return {**_linear(d[y], design(d, x, const)), "_y": y, "_x": x}


def wls(data, y: str, x: list[str], weights: str) -> dict:
    """Weights are inverse error variances. Fit statistics are weighted."""
    d = _clean(data, [y, *x, weights])
    if (d[weights] <= 0).any():
        raise ValueError("Weights must be positive.")
    w = np.sqrt(d[weights])
    return _linear(d[y] * w, design(d, x).mul(w, axis=0), kind="WLS")


def iv(data, y: str, exog: list[str], endog: list[str], instruments: list[str]) -> dict:
    if len(instruments) < len(endog):
        raise ValueError("Need at least one instrument per endogenous variable.")
    d = _clean(data, [y, *exog, *endog, *instruments])
    return _linear(d[y], design(d, exog + endog), design(d, exog + instruments), "2SLS")


def ridge(data, y: str, x: list[str], alpha: float = 1.0) -> dict:
    """Ridge on standardised regressors; the intercept is not penalised."""
    d = _clean(data, [y, *x])
    if len(d) < 3 or alpha < 0:
        raise ValueError("Need at least 3 observations and alpha >= 0.")
    sd = d[x].std()
    if (sd == 0).any():
        raise ValueError("Ridge regressors must vary.")
    Z = ((d[x] - d[x].mean()) / sd).to_numpy()
    b = np.linalg.solve(Z.T @ Z + alpha * np.eye(len(x)), Z.T @ (d[y] - d[y].mean()))
    slopes = b / sd.to_numpy()
    const = d[y].mean() - float(d[x].mean().to_numpy() @ slopes)
    return {"model": "Ridge", "nobs": len(d), "alpha": alpha,
            "params": {"const": float(const), **dict(zip(x, slopes.tolist()))}}


def _statsmodels():
    try:
        import statsmodels.api as sm
        return sm
    except ImportError as exc:
        raise RuntimeError("This method needs statsmodels, which is not installed.") from exc


def binary(data, y: str, x: list[str], link: str = "logit") -> dict:
    sm, d = _statsmodels(), _clean(data, [y, *x])
    if set(d[y]) != {0, 1} or len(d) <= len(x) + 1:
        raise ValueError("Need a 0/1 outcome with both classes and enough rows.")
    model = {"logit": sm.Logit, "probit": sm.Probit}[link]
    r = model(d[y], design(d, x)).fit(disp=False)
    return {"model": link, "nobs": len(d), "params": r.params.to_dict(),
            "p_values": r.pvalues.to_dict(), "pseudo_r2": float(r.prsquared),
            "converged": bool(r.mle_retvals["converged"]), "_model": r}


def series_block(data, cols: list[str]) -> pd.DataFrame:
    """Trim missing ends; reject interior gaps, which would distort lags."""
    d = data[cols]
    good = np.flatnonzero(d.notna().all(axis=1))
    if not len(good):
        raise ValueError("No complete observations.")
    d = d.iloc[good[0]:good[-1] + 1]
    if d.isna().any().any():
        raise ValueError("Time series has interior missing values.")
    return d.reset_index(drop=True)


def arima(data, y: str, order: tuple[int, int, int] = (1, 0, 0)) -> dict:
    _statsmodels()
    from statsmodels.tsa.arima.model import ARIMA
    s = series_block(data, [y])[y]
    if len(s) < max(10, 3 * (sum(order) + 1)):
        raise ValueError("Series is too short for this ARIMA order.")
    r = ARIMA(s, order=order).fit()
    return {"model": "ARIMA", "nobs": len(s), "order": order,
            "params": r.params.to_dict(), "aic": float(r.aic), "bic": float(r.bic),
            "converged": bool(r.mle_retvals.get("converged", True)), "_model": r}


def var(data, cols: list[str], lags: int = 1) -> dict:
    _statsmodels()
    from statsmodels.tsa.api import VAR
    d = series_block(data, cols)
    if len(cols) < 2 or lags < 1 or len(d) - lags <= len(cols) * lags + 1:
        raise ValueError("VAR needs 2+ variables, 1+ lags and a longer sample.")
    r = VAR(d).fit(lags)
    return {"model": "VAR", "nobs": int(r.nobs), "lags": lags,
            "params": r.params.to_dict(), "stable": bool(r.is_stable()),
            "_model": r, "_data": d}