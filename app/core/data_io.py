"""CSV loading and transformations."""
from pathlib import Path
import numpy as np
import pandas as pd

SAMPLE = Path(__file__).resolve().parents[1] / "assets/sample_data/macro_sample.csv"


def load_csv(path: str | Path) -> pd.DataFrame:
    """Load numeric columns. Missing values stay NaN so time spacing survives."""
    raw = pd.read_csv(path)
    raw.columns = [str(c).strip() for c in raw.columns]
    if raw.columns.duplicated().any():
        raise ValueError("Column names must be unique.")
    data = raw.apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan)
    data = data.dropna(axis=1, how="all")  # drops text and date columns
    if data.empty:
        raise ValueError("No numeric data found.")
    return data


def load_sample() -> pd.DataFrame:
    return load_csv(SAMPLE)


def log(s: pd.Series) -> pd.Series:
    if (s.dropna() <= 0).any():
        raise ValueError("log needs strictly positive values.")
    return np.log(s)


def diff(s: pd.Series, periods: int = 1) -> pd.Series:
    return s.diff(periods)


def growth(s: pd.Series, periods: int = 1) -> pd.Series:
    """Percentage change; division by zero gives NaN."""
    return 100 * (s / s.shift(periods).replace(0, np.nan) - 1)


def lag(s: pd.Series, periods: int = 1) -> pd.Series:
    if periods < 0:
        raise ValueError("Lag must be zero or positive.")
    return s.shift(periods)


def describe(data: pd.DataFrame) -> dict:
    stats = data.describe().T
    stats["missing"] = data.isna().sum()
    return stats.to_dict("index")