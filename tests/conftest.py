"""Shared pytest fixtures.

A *fixture* is a function pytest runs before a test and passes in as an
argument. ``tmp_path`` is a built-in fixture giving each test its own empty
temporary folder, so tests never touch the real ``data/expenses.db``.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from database import Database
from expense import ExpenseManager, rows_to_dataframe


@pytest.fixture(autouse=True)
def _isolate_data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point every test at a temporary data folder.

    Code that reads ``settings.json`` (or opens the default database) then
    never sees the developer's real ``data/`` folder.
    """
    monkeypatch.setenv("EXPENSE_DB_PATH", str(tmp_path / "isolated" / "expenses.db"))


@pytest.fixture
def db(tmp_path: Path) -> Database:
    return Database(tmp_path / "test_expenses.db")


@pytest.fixture
def manager(db: Database) -> ExpenseManager:
    return ExpenseManager(db)


@pytest.fixture
def valid_fields() -> dict:
    return {
        "amount": 250.5,
        "category": "Food",
        "description": "Lunch with friends",
        "expense_date": date(2026, 3, 15),
        "payment_method": "UPI",
        "notes": "Birthday treat",
    }


def make_df(rows: list[tuple[str, float, str]]) -> pd.DataFrame:
    """Build an expenses DataFrame from (date, amount, category) tuples."""
    records = [
        {
            "id": i + 1,
            "expense_date": day,
            "description": f"Item {i + 1}",
            "category": category,
            "amount": amount,
            "payment_method": "Cash" if i % 2 else "UPI",
            "notes": "",
            "created_at": "2026-01-01T00:00:00",
            "updated_at": "2026-01-01T00:00:00",
        }
        for i, (day, amount, category) in enumerate(rows)
    ]
    return rows_to_dataframe(records)
