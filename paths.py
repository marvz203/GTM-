
import os
import sys
from pathlib import Path

# Application resource directory
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent


def resource_path(*parts):
    return str(BASE_DIR.joinpath(*parts))


def user_data_path(*parts):
    """Create and return a writable user-data directory."""
    app_data = Path(os.getenv("LOCALAPPDATA", Path.home()))
    folder = app_data / "GTM_System"

    target = folder.joinpath(*parts)
    target.mkdir(parents=True, exist_ok=True)

    return str(target)
