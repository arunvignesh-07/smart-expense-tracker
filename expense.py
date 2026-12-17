"""Business logic for expenses and categories.

The UI talks to ``ExpenseManager``; ``ExpenseManager`` validates input and
then calls ``Database``. Keeping validation here (not in the UI) means the
same rules apply no matter where data comes from, and they can be tested
without starting Streamlit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import pandas as pd

from config import (
    MAX_AMOUNT,
    MAX_CATEGORY_LENGTH,
    MAX_DESCRIPTION_LENGTH,
    MAX_NOTES_LENGTH,
    PAYMENT_METHODS,
)
from database import Database

EXPENSE_COLUMNS = [
    "id",
    "expense_date",
    "description",
    "category",
    "amount",
    "payment_method",
    "notes",
    "created_at",
    "updated_at",
]


class ValidationError(ValueError):
    """Raised when user input breaks a business rule."""


@dataclass(frozen=True)
class Expense:
    """A validated expense.

    ``@dataclass`` writes the ``__init__`` and ``__repr__`` methods for us;
    ``frozen=True`` makes instances read-only so they can't be changed
    accidentally after validation.
    """

    amount: float
    category: str
    description: str
    expense_date: date
    payment_method: str
    notes: str = ""


@dataclass
class ExpenseFilter:
    """Search / filter / sort options for listing expenses."""

    search_text: str = ""
    categories: list[str] = field(default_factory=list)
    payment_methods: list[str] = field(default_factory=list)
    start_date: date | None = None
    end_date: date | None = None
    sort_by: str = "expense_date"
    descending: bool = True


# ---------------------------------------------------------------------- #
# Validation helpers
# ---------------------------------------------------------------------- #
def parse_amount(value: Any) -> float:
    """Convert ``value`` to a positive amount rounded to 2 decimals."""
    if isinstance(value, bool):  # bool is a subclass of int; reject it
        raise ValidationError("Amount must be a number.")
    try:
        amount = float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        raise ValidationError("Amount must be a number.") from None
    if amount != amount or amount in (float("inf"), float("-inf")):  # NaN/inf
        raise ValidationError("Amount must be a finite number.")
    amount = round(amount, 2)
    if amount <= 0:
        raise ValidationError("Amount must be greater than zero.")
    if amount > MAX_AMOUNT:
        raise ValidationError(f"Amount cannot exceed {MAX_AMOUNT:,.0f}.")
    return amount


def parse_date(value: Any) -> date:
    """Accept a ``date``, ``datetime`` or ISO string (YYYY-MM-DD)."""
    if isinstance(value, datetime):
        result = value.date()
    elif isinstance(value, date):
        result = value
    elif isinstance(value, str):
        try:
            result = date.fromisoformat(value.strip())
        except ValueError:
            raise ValidationError("Date must be in YYYY-MM-DD format.") from None
    else:
        raise ValidationError("A valid date is required.")
    if result > date.today():
        raise ValidationError("Expense date cannot be in the future.")
    if result.year < 1900:
        raise ValidationError("Expense date is too far in the past.")
    return result


def clean_text(
    value: Any,
    field_name: str,
    max_length: int,
    required: bool,
    single_line: bool = True,
) -> str:
    """Trim whitespace and enforce required/length rules.

    ``single_line`` collapses runs of spaces/newlines into one space;
    notes keep their line breaks so it is turned off for them.
    """
    text = "" if value is None else str(value).strip()
    if single_line:
        text = " ".join(text.split())
    if required and not text:
        raise ValidationError(f"{field_name} is required.")
    if len(text) > max_length:
        raise ValidationError(f"{field_name} must be at most {max_length} characters.")
    return text


# ---------------------------------------------------------------------- #
# Service
# ---------------------------------------------------------------------- #
class ExpenseManager:
    """High-level operations used by the user interface."""

    def __init__(self, database: Database) -> None:
        self.db = database

    # -- validation ------------------------------------------------------
    def validate(
        self,
        amount: Any,
        category: Any,
        description: Any,
        expense_date: Any,
        payment_method: Any,
        notes: Any = "",
    ) -> Expense:
        """Check every field and return a clean ``Expense``.

        Raises ``ValidationError`` listing *all* problems at once, so the
        user can fix them in one go.
        """
        errors: list[str] = []
        cleaned: dict[str, Any] = {}

        checks = {
            "amount": lambda: parse_amount(amount),
            "description": lambda: clean_text(
                description, "Description", MAX_DESCRIPTION_LENGTH, required=True
            ),
            "notes": lambda: clean_text(
                notes, "Notes", MAX_NOTES_LENGTH, required=False, single_line=False
            ),
            "expense_date": lambda: parse_date(expense_date),
            "category": lambda: self._validate_category(category),
            "payment_method": lambda: self._validate_payment_method(payment_method),
        }
        for key, check in checks.items():
            try:
                cleaned[key] = check()
            except ValidationError as exc:
                errors.append(str(exc))

        if errors:
            raise ValidationError(" ".join(errors))
        return Expense(**cleaned)

    def _validate_category(self, category: Any) -> str:
        name = clean_text(category, "Category", MAX_CATEGORY_LENGTH, required=True)
        for existing in self.get_category_names():
            if existing.lower() == name.lower():
                return existing  # use the stored spelling
        raise ValidationError(f"Unknown category '{name}'.")

    @staticmethod
    def _validate_payment_method(method: Any) -> str:
        if method not in PAYMENT_METHODS:
            raise ValidationError("Please choose a valid payment method.")
        return str(method)

    # -- CRUD ------------------------------------------------------------
    def add_expense(self, **fields: Any) -> int:
        expense = self.validate(**fields)
        return self.db.add_expense(**expense.__dict__)

    def get_expense(self, expense_id: int) -> dict[str, Any] | None:
        return self.db.get_expense(int(expense_id))

    def update_expense(self, expense_id: int, **fields: Any) -> None:
        expense = self.validate(**fields)
        if not self.db.update_expense(int(expense_id), **expense.__dict__):
            raise ValidationError(f"Expense #{expense_id} no longer exists.")

    def delete_expense(self, expense_id: int) -> None:
        if not self.db.delete_expense(int(expense_id)):
            raise ValidationError(f"Expense #{expense_id} no longer exists.")

    def delete_all_expenses(self) -> int:
        return self.db.delete_all_expenses()

    def count(self) -> int:
        return self.db.count_expenses()

    # -- querying --------------------------------------------------------
    def list_expenses(self, filters: ExpenseFilter | None = None) -> pd.DataFrame:
        """Return matching expenses as a typed pandas DataFrame."""
        filters = filters or ExpenseFilter()
        if (
            filters.start_date
            and filters.end_date
            and filters.start_date > filters.end_date
        ):
            raise ValidationError("Start date must be on or before end date.")
        rows = self.db.search_expenses(
            search_text=filters.search_text,
            categories=filters.categories,
            payment_methods=filters.payment_methods,
            start_date=filters.start_date,
            end_date=filters.end_date,
            sort_by=filters.sort_by,
            descending=filters.descending,
        )
        return rows_to_dataframe(rows)

    # -- categories ------------------------------------------------------
    def get_categories(self) -> list[dict[str, Any]]:
        return self.db.get_categories()

    def get_category_names(self) -> list[str]:
        return [row["name"] for row in self.db.get_categories()]

    def add_category(self, name: Any) -> str:
        clean_name = clean_text(name, "Category", MAX_CATEGORY_LENGTH, required=True)
        if self.db.category_exists(clean_name):
            raise ValidationError(f"Category '{clean_name}' already exists.")
        self.db.add_category(clean_name)
        return clean_name

    def delete_category(self, name: str) -> None:
        in_use = self.db.count_expenses_in_category(name)
        if in_use:
            raise ValidationError(
                f"'{name}' is used by {in_use} expense(s); "
                "re-categorise them before deleting it."
            )
        if not self.db.delete_category(name):
            raise ValidationError("Default categories cannot be deleted.")


def rows_to_dataframe(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Turn database rows into a DataFrame with proper column types."""
    df = pd.DataFrame(rows, columns=EXPENSE_COLUMNS)
    df["id"] = df["id"].astype("int64")
    df["amount"] = df["amount"].astype("float64")
    df["expense_date"] = pd.to_datetime(df["expense_date"])
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["updated_at"] = pd.to_datetime(df["updated_at"])
    for column in ("description", "category", "payment_method", "notes"):
        df[column] = df[column].astype("string")
    return df
