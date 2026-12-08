"""Where exported files live. Plain Python, so tests can import it."""
import os
from pathlib import Path


def export_dir() -> Path:
    """Folder for exported and importable CSV files, created if missing.

    On Android this is the app's external files folder, which needs no storage
    permission. Elsewhere it is ~/GretlMobile.
    """
    base = None
    try:
        from jnius import autoclass
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        folder = activity.getExternalFilesDir(None)
        base = folder.getAbsolutePath() if folder else None
    except Exception:
        pass
    base = base or os.environ.get("ANDROID_PRIVATE") or str(Path.home() / "GretlMobile")
    path = Path(base) / "exports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def list_exports() -> list:
    """CSV file names in the export folder, newest first."""
    try:
        files = sorted(export_dir().glob("*.csv"),
                       key=lambda f: f.stat().st_mtime, reverse=True)
    except OSError:
        return []
    return [f.name for f in files]
