"""Application-wide constants and settings.

Keeping these values in one place means the rest of the code never
"hardcodes" them, so changing a category or the currency symbol is a
one-line edit here.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "Smart Expense Tracker"
APP_DEVELOPER = "Arunvignesh R S"

# Keep in step with pyproject.toml, desktop/package.json and mobile/package.json
# (tests/test_config.py checks this).
APP_VERSION = "1.2.0"

# True when running inside a web browser (the installable app, via Pyodide).
IS_BROWSER = sys.platform == "emscripten"

# Folder that contains this file, i.e. the project root.
BASE_DIR = Path(__file__).resolve().parent

DEFAULT_DB_PATH = BASE_DIR / "data" / "expenses.db"

# In the browser / packaged apps, this folder is persisted to the device's
# storage (IndexedDB); the build scripts mount it under this exact path.
BROWSER_DATA_DIR = "/home/pyodide/data"


def detect_runtime() -> str:
    """Where the app is running: "server", "web", "desktop" or "android".

    The web and Android builds set EXPENSE_RUNTIME explicitly. The desktop app
    runs Python inside Node.js (Electron), which we detect via ``js.process``.
    """
    if not IS_BROWSER:
        return "server"
    if os.environ.get("EXPENSE_RUNTIME"):
        return os.environ["EXPENSE_RUNTIME"]
    try:
        import js  # only available under Pyodide

        if getattr(getattr(js, "process", None), "versions", None) is not None:
            return "desktop"
    except ImportError:
        pass
    return "web"


RUNTIME = detect_runtime()


def get_db_path() -> Path:
    """Database location; override it with the EXPENSE_DB_PATH variable.

    Read on every call (not once at import) so tests and deployments can
    point the app at a different file.
    """
    default = Path(BROWSER_DATA_DIR) / "expenses.db" if IS_BROWSER else DEFAULT_DB_PATH
    return Path(os.environ.get("EXPENSE_DB_PATH", default))


CURRENCY_SYMBOL = os.environ.get("EXPENSE_CURRENCY", "₹")

# Storage warnings (spec §4.1). The Windows and Android apps can't measure the
# device's free space, so usage is measured against a fixed budget for the
# app's own files and is always labelled as an app budget, never device storage.
STORAGE_BUDGET_BYTES = 200 * 1024 * 1024  # 200 MB
STORAGE_WARNING_PCT = 75.0  # warning from 75 % ...
STORAGE_CRITICAL_PCT = 90.0  # ... critical from 90 %
STORAGE_RECOVERY_PCT = 70.0  # a warning clears only below 70 %

DEFAULT_CATEGORIES: tuple[str, ...] = (
    "Food",
    "Transportation",
    "Education",
    "Shopping",
    "Entertainment",
    "Healthcare",
    "Bills",
    "Others",
)

PAYMENT_METHODS: tuple[str, ...] = (
    "Cash",
    "UPI",
    "Debit Card",
    "Credit Card",
    "Net Banking",
    "Digital Wallet",
    "Other",
)

# Validation limits.
MAX_AMOUNT = 10_000_000.0
MAX_DESCRIPTION_LENGTH = 120
MAX_NOTES_LENGTH = 500
MAX_CATEGORY_LENGTH = 30
