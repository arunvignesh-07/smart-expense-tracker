"""Tests for CSV import (importer.py)."""

from __future__ import annotations

from datetime import date

import pytest

import analytics
from expense import ExpenseManager, ValidationError
from importer import import_expenses


def _csv(*lines: str) -> bytes:
    return ("\n".join(lines) + "\n").encode("utf-8")


def test_round_trip_export_then_import(manager: ExpenseManager, tmp_path) -> None:
    manager.add_category("Pets")
    manager.add_expense(
        amount=120,
        category="Pets",
        description="Dog food",
        expense_date=date(2026, 3, 1),
        payment_method="UPI",
        notes="multi\nline",
    )
    exported = analytics.to_csv_bytes(manager.list_expenses())

    from database import Database

    other_device = ExpenseManager(Database(tmp_path / "other.db"))
    result = import_expenses(other_device, exported)

    assert result.added == 1 and result.failed == 0
    assert result.new_categories == ["Pets"]
    row = other_device.list_expenses().iloc[0]
    assert (row["description"], row["amount"], row["notes"]) == ("Dog food", 120.0, "multi\nline")


def test_reimport_skips_duplicates(manager: ExpenseManager) -> None:
    data = _csv("Date,Description,Category,Amount", "2026-01-05,Coffee,Food,45")
    assert import_expenses(manager, data).added == 1
    second = import_expenses(manager, data)
    assert second.added == 0 and second.duplicates == 1
    assert manager.count() == 1


def test_invalid_rows_reported_valid_rows_kept(manager: ExpenseManager) -> None:
    data = _csv(
        "date,description,category,amount,payment method",
        "2026-01-05,Coffee,Food,45,Cash",
        "2026-01-06,,Food,10,Cash",
        "2026-01-07,Refund,Food,-5,Cash",
        "not-a-date,Tea,Food,5,Bitcoin",
    )
    result = import_expenses(manager, data)
    assert result.added == 1
    assert result.failed == 3
    assert result.errors[0].startswith("Row 3:")
    assert "greater than zero" in result.errors[1]


def test_unknown_payment_method_becomes_other(manager: ExpenseManager) -> None:
    data = _csv("Date,Description,Category,Amount,Payment", "2026-01-05,X,Food,1,Bitcoin")
    import_expenses(manager, data)
    assert manager.list_expenses().iloc[0]["payment_method"] == "Other"


@pytest.mark.parametrize(
    "data, message",
    [
        (_csv("Date,Description,Amount", "2026-01-05,Coffee,45"), "Missing required column"),
        (b"\xff\xfe\x00bad", "UTF-8"),
        (b"", "could not be read"),
    ],
)
def test_bad_files_rejected(manager: ExpenseManager, data: bytes, message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        import_expenses(manager, data)
    assert manager.count() == 0
