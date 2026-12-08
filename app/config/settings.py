"""App-wide defaults. Plain Python only, so core and tests can import it."""
from pathlib import Path

APP_NAME = "Gretl Mobile"
# main.py keeps its own __version__ because Buildozer tools look for it there.

APP_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DATA = APP_DIR / "assets" / "sample_data" / "macro_sample.csv"
CRASH_LOG_NAME = "crash.log"

# Modelling and forecasting
DEFAULT_ARIMA_ORDER = (1, 0, 0)
DEFAULT_VAR_LAGS = 1
DEFAULT_RIDGE_ALPHA = 1.0
DEFAULT_HORIZON = 8
DEFAULT_CONFIDENCE = 0.95
FAN_INNER_CONFIDENCE = 0.50

# Display limits
MAX_TABLE_ROWS = 100
MAX_CONSOLE_CHARS = 4000
CHART_HEIGHT_DP = 300