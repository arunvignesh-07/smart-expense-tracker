"""Tests for the SQLite layer (database.py)."""

from __future__ import annotations

from datetime import date

import pytest

from config import DEFAULT_CATEGORIES
from database import Database, DatabaseError


def _add(db: Database, **overrides) -> int:
    fields = {
        "amount": 100.0,
        "category": "Food",
        "description": "Groceries",
        "expense_date": date(2026, 1, 10),
        "payment_method": "Cash",
        "notes": "",
    }
    fields.update(overrides)
    return db.add_expense(**fields)


def test_schema_seeds_default_categories(db: Database) -> None:
    names = [row["name"] for row in db.get_categories()]
    assert names == list(DEFAULT_CATEGORIES)


def test_initialize_is_idempotent(tmp_path) -> None:
    path = tmp_path / "x.db"
    Database(path)
    db = Database(path)  # second start must not duplicate categories
    assert len(db.get_categories()) == len(DEFAULT_CATEGORIES)


def test_add_and_get_expense(db: Database) -> None:
    expense_id = _add(db, notes="weekly shop")
    row = db.get_expense(expense_id)
    assert row is not None
    assert row["amount"] == 100.0
    assert row["expense_date"] == "2026-01-10"
    assert row["notes"] == "weekly shop"
    assert row["created_at"] == row["updated_at"]


def test_get_missing_expense_returns_none(db: Database) -> None:
    assert db.get_expense(999) is None


def test_update_expense_changes_fields_and_timestamp(db: Database) -> None:
    expense_id = _add(db)
    with db.connect() as conn:  # backdate so the new timestamp differs
        conn.execute(
            "UPDATE expenses SET updated_at = '2000-01-01T00:00:00' WHERE id = ?",
            (expense_id,),
        )
    changed = db.update_expense(
        expense_id, 75.0, "Bills", "Electricity", date(2026, 2, 1), "UPI", "paid"
    )
    row = db.get_expense(expense_id)
    assert changed is True
    assert (row["amount"], row["category"], row["description"]) == (75.0, "Bills", "Electricity")
    assert row["updated_at"] != "2000-01-01T00:00:00"


def test_update_missing_expense_returns_false(db: Database) -> None:
    assert db.update_expense(42, 1.0, "Food", "x", date(2026, 1, 1), "Cash") is False


def test_delete_expense(db: Database) -> None:
    expense_id = _add(db)
    assert db.delete_expense(expense_id) is True
    assert db.get_expense(expense_id) is None
    assert db.delete_expense(expense_id) is False


def test_check_constraint_rejects_non_positive_amount(db: Database) -> None:
    with pytest.raises(DatabaseError):
        _add(db, amount=-5)


def test_search_filters_and_sorting(db: Database) -> None:
    _add(db, amount=10, description="Coffee", category="Food", expense_date=date(2026, 1, 1))
    _add(
        db,
        amount=500,
        description="Bus pass",
        category="Transportation",
        payment_method="UPI",
        expense_date=date(2026, 1, 5),
    )
    _add(
        db,
        amount=50,
        description="Coffee beans",
        category="Food",
        expense_date=date(2026, 2, 1),
        notes="",
    )

    assert len(db.search_expenses(search_text="coffee")) == 2
    assert len(db.search_expenses(categories=["Transportation"])) == 1
    assert len(db.search_expenses(payment_methods=["UPI"])) == 1
    in_january = db.search_expenses(start_date=date(2026, 1, 1), end_date=date(2026, 1, 31))
    assert len(in_january) == 2

    by_amount = db.search_expenses(sort_by="amount", descending=False)
    assert [r["amount"] for r in by_amount] == [10, 50, 500]
    by_date = db.search_expenses()
    assert by_date[0]["expense_date"] == "2026-02-01"


def test_search_is_safe_from_sql_injection(db: Database) -> None:
    _add(db)
    assert db.search_expenses(search_text="'; DROP TABLE expenses; --") == []
    assert db.count_expenses() == 1  # table still exists


def test_search_rejects_unknown_sort_column(db: Database) -> None:
    with pytest.raises(ValueError):
        db.search_expenses(sort_by="amount; DROP TABLE expenses")


def test_custom_categories(db: Database) -> None:
    db.add_category("Travel")
    assert db.category_exists("travel")  # case-insensitive
    with pytest.raises(DatabaseError):
        db.add_category("TRAVEL")  # UNIQUE COLLATE NOCASE
    assert db.delete_category("Travel") is True
    assert db.delete_category("Food") is False  # defaults are protected


def test_data_persists_across_connections(tmp_path) -> None:
    """Simulates an app restart: a new Database object on the same file."""
    path = tmp_path / "persist.db"
    first = Database(path)
    expense_id = _add(first, description="Persisted")
    restarted = Database(path)
    assert restarted.get_expense(expense_id)["description"] == "Persisted"
