"""CSV loading, data entry, export and transformations."""
import io
import re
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


# ---- Data entry ---------------------------------------------------------

def add_column(data: pd.DataFrame | None, name: str) -> pd.DataFrame:
    """Return data with a new empty variable. data=None starts a new dataset."""
    name = name.strip()
    if not name.isidentifier() or name == "const":
        raise ValueError("Use a name with letters, digits and _ that does not "
                         "start with a digit (\"const\" is reserved).")
    if data is None:
        return pd.DataFrame({name: pd.Series(dtype=float)})
    if name in data:
        raise ValueError(f"Variable '{name}' already exists.")
    out = data.copy()
    out[name] = np.nan
    return out


def parse_number(text: str, name: str = "value") -> float:
    """Blank means missing (NaN). Anything else must be a finite number."""
    text = text.strip()
    if not text:
        return float("nan")
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"'{text}' is not a number (variable {name}).") from None
    if not np.isfinite(value):
        raise ValueError(f"'{text}' is not a finite number (variable {name}).")
    return value


def append_row(data: pd.DataFrame, values: dict) -> pd.DataFrame:
    """Return data with one more observation; values maps variable -> text."""
    if len(data.columns) == 0:
        raise ValueError("Add a variable first.")
    row = [parse_number(str(values.get(c, "")), c) for c in data.columns]
    if np.isnan(row).all():
        raise ValueError("Enter at least one value.")
    out = data.copy()
    out.loc[len(out)] = row  # data always has a 0..n-1 index
    return out.reset_index(drop=True)


def drop_last_row(data: pd.DataFrame) -> pd.DataFrame:
    if data.empty:
        raise ValueError("There are no rows to remove.")
    return data.iloc[:-1].reset_index(drop=True)


# ---- Export and import --------------------------------------------------

def to_csv_text(data: pd.DataFrame) -> str:
    """CSV with a header row and no index; missing values are empty cells."""
    if data.empty:
        raise ValueError("There is no data to export yet.")
    return data.to_csv(index=False)


def load_csv_text(text: str) -> pd.DataFrame:
    if not text or not text.strip():
        raise ValueError("Nothing to import: the text is empty.")
    return load_csv(io.StringIO(text))


def safe_filename(name: str) -> str:
    """Keep only the file name part and make sure it ends in .csv."""
    name = name.strip().replace("\\", "/").split("/")[-1]
    name = re.sub(r"[^\w.-]+", "_", name).strip("._")
    if not name:
        raise ValueError("Enter a file name.")
    return name if name.lower().endswith(".csv") else name + ".csv"


def export_csv(data: pd.DataFrame, folder: str | Path, filename: str) -> Path:
    """Write data to folder/filename and return the full path."""
    text = to_csv_text(data)
    path = Path(folder) / safe_filename(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path
