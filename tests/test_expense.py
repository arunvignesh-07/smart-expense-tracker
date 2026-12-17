"""Tests for business rules and validation (expense.py)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from expense import ExpenseFilter, ExpenseManager, ValidationError, parse_amount


def test_add_and_retrieve_expense(manager: ExpenseManager, valid_fields: dict) -> None:
    expense_id = manager.add_expense(**valid_fields)
    stored = manager.get_expense(expense_id)
    assert stored["amount"] == 250.5
    assert stored["description"] == "Lunch with friends"


def test_list_expenses_returns_typed_dataframe(manager, valid_fields) -> None:
    manager.add_expense(**valid_fields)
    df = manager.list_expenses()
    assert len(df) == 1
    assert str(df["expense_date"].dtype).startswith("datetime64")
    assert df["amount"].dtype == "float64"


def test_empty_list_has_expected_columns(manager) -> None:
    df = manager.list_expenses()
    assert df.empty
    assert {"amount", "category", "expense_date"} <= set(df.columns)


def test_update_expense(manager, valid_fields) -> None:
    expense_id = manager.add_expense(**valid_fields)
    manager.update_expense(expense_id, **{**valid_fields, "amount": "99.999"})
    assert manager.get_expense(expense_id)["amount"] == 100.0  # rounded


def test_update_missing_expense_raises(manager, valid_fields) -> None:
    with pytest.raises(ValidationError, match="no longer exists"):
        manager.update_expense(12345, **valid_fields)


def test_delete_expense(manager, valid_fields) -> None:
    expense_id = manager.add_expense(**valid_fields)
    manager.delete_expense(expense_id)
    assert manager.get_expense(expense_id) is None
    with pytest.raises(ValidationError):
        manager.delete_expense(expense_id)


@pytest.mark.parametrize("bad", [0, -1, "-20", "abc", "", None, float("nan"), True, 1e12])
def test_invalid_amounts_rejected(bad) -> None:
    with pytest.raises(ValidationError):
        parse_amount(bad)


@pytest.mark.parametrize("good, expected", [(10, 10.0), ("1,250.50", 1250.5), (" 3.333 ", 3.33)])
def test_valid_amounts_parsed(good, expected) -> None:
    assert parse_amount(good) == expected


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("description", "   ", "Description is required"),
        ("description", "x" * 121, "at most 120"),
        ("category", "Unicorns", "Unknown category"),
        ("payment_method", "Bitcoin", "valid payment method"),
        ("expense_date", date.today() + timedelta(days=1), "future"),
        ("expense_date", "15/03/2026", "YYYY-MM-DD"),
        ("notes", "n" * 501, "at most 500"),
    ],
)
def test_invalid_fields_rejected(manager, valid_fields, field, value, message) -> None:
    with pytest.raises(ValidationError, match=message):
        manager.add_expense(**{**valid_fields, field: value})
    assert manager.count() == 0  # nothing was saved


def test_all_errors_reported_together(manager, valid_fields) -> None:
    with pytest.raises(ValidationError) as info:
        manager.add_expense(**{**valid_fields, "amount": -1, "description": ""})
    assert "greater than zero" in str(info.value)
    assert "Description is required" in str(info.value)


def test_text_is_cleaned_and_category_case_normalised(manager, valid_fields) -> None:
    expense_id = manager.add_expense(
        **{
            **valid_fields,
            "description": "  Lunch   at  cafe ",
            "category": "food",
            "expense_date": "2026-03-01",
        }
    )
    stored = manager.get_expense(expense_id)
    assert stored["description"] == "Lunch at cafe"
    assert stored["category"] == "Food"


def test_filtering_through_manager(manager, valid_fields) -> None:
    manager.add_expense(**valid_fields)
    manager.add_expense(**{**valid_fields, "category": "Bills", "description": "Internet"})
    result = manager.list_expenses(ExpenseFilter(categories=["Bills"]))
    assert result["description"].tolist() == ["Internet"]


def test_invalid_date_range_rejected(manager) -> None:
    with pytest.raises(ValidationError, match="Start date"):
        manager.list_expenses(ExpenseFilter(start_date=date(2026, 2, 1), end_date=date(2026, 1, 1)))


def test_custom_category_lifecycle(manager, valid_fields) -> None:
    assert manager.add_category("  Pets ") == "Pets"
    with pytest.raises(ValidationError, match="already exists"):
        manager.add_category("pets")
    manager.add_expense(**{**valid_fields, "category": "Pets"})
    with pytest.raises(ValidationError, match="used by 1"):
        manager.delete_category("Pets")


def test_default_category_cannot_be_deleted(manager) -> None:
    with pytest.raises(ValidationError, match="Default categories"):
        manager.delete_category("Food")
