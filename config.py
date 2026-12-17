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

# True when running inside a web browser (the installable app, via Pyodide).
IS_BROWSER = sys.platform == "emscripten"

# Folder that contains this file, i.e. the project root.
BASE_DIR = Path(__file__).resolve().parent

DEFAULT_DB_PATH = BASE_DIR / "data" / "expenses.db"


def get_db_path() -> Path:
    """Database location; override it with the EXPENSE_DB_PATH variable.

    Read on every call (not once at import) so tests and deployments can
    point the app at a different file.
    """
    return Path(os.environ.get("EXPENSE_DB_PATH", DEFAULT_DB_PATH))


CURRENCY_SYMBOL = os.environ.get("EXPENSE_CURRENCY", "₹")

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
