"""Import expenses from CSV (e.g. a backup exported on another device).

Accepts the CSV produced by the app's own "Export" buttons, and also
similar files with columns such as ``date, description, category, amount``.
Every row goes through the same validation as the add-expense form.
Rows identical to an existing expense are skipped, so importing the same
backup twice does not create duplicates.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field

import pandas as pd

from config import MAX_CATEGORY_LENGTH, PAYMENT_METHODS
from expense import ExpenseManager, ValidationError

MAX_IMPORT_ROWS = 20_000

# Accepted header spellings (lower-cased, spaces/underscores removed) -> field.
_HEADER_ALIASES = {
    "date": "expense_date",
    "expensedate": "expense_date",
    "description": "description",
    "category": "category",
    "amount": "amount",
    "paymentmethod": "payment_method",
    "payment": "payment_method",
    "method": "payment_method",
    "notes": "notes",
    "note": "notes",
}
REQUIRED_FIELDS = ("expense_date", "description", "category", "amount")


@dataclass
class ImportResult:
    added: int = 0
    duplicates: int = 0
    new_categories: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)  # "Row 5: Amount must be ..."

    @property
    def failed(self) -> int:
        return len(self.errors)


def _normalise_header(name: str) -> str:
    key = str(name).strip().lower().replace(" ", "").replace("_", "")
    return _HEADER_ALIASES.get(key, "")


def read_csv(data: bytes) -> pd.DataFrame:
    """Parse CSV bytes into a DataFrame with the app's field names."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValidationError("The file must be UTF-8 encoded CSV.") from None
    try:
        raw = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    except (pd.errors.ParserError, pd.errors.EmptyDataError):
        raise ValidationError("This file could not be read as CSV.") from None

    rename = {col: _normalise_header(col) for col in raw.columns if _normalise_header(col)}
    df = raw.rename(columns=rename)[list(dict.fromkeys(rename.values()))]
    missing = [name for name in REQUIRED_FIELDS if name not in df.columns]
    if missing:
        readable = ", ".join(m.replace("expense_", "").replace("_", " ") for m in missing)
        raise ValidationError(f"Missing required column(s): {readable}.")
    if len(df) > MAX_IMPORT_ROWS:
        raise ValidationError(f"Files are limited to {MAX_IMPORT_ROWS:,} rows.")
    for optional in ("payment_method", "notes"):
        if optional not in df.columns:
            df[optional] = ""
    return df


def _fingerprint(expense_date, description, category, amount, payment_method) -> tuple:
    return (
        str(expense_date)[:10],
        str(description).strip().lower(),
        str(category).strip().lower(),
        round(float(amount), 2),
        str(payment_method).strip().lower(),
    )


def import_expenses(manager: ExpenseManager, data: bytes) -> ImportResult:
    """Validate and insert expenses from CSV bytes."""
    df = read_csv(data)
    result = ImportResult()

    existing = manager.list_expenses()
    seen = {
        _fingerprint(r.expense_date.date(), r.description, r.category, r.amount, r.payment_method)
        for r in existing.itertuples()
    }

    # Create categories that exist in the file but not yet on this device.
    known = {name.lower() for name in manager.get_category_names()}
    for name in df["category"].str.strip().unique():
        if name and name.lower() not in known and len(name) <= MAX_CATEGORY_LENGTH:
            result.new_categories.append(manager.add_category(name))
            known.add(name.lower())

    valid_rows = []
    for index, row in enumerate(df.to_dict("records"), start=2):  # row 1 is the header
        method = str(row["payment_method"]).strip() or "Other"
        if method not in PAYMENT_METHODS:
            method = "Other"
        try:
            expense = manager.validate(
                amount=row["amount"],
                category=row["category"],
                description=row["description"],
                expense_date=str(row["expense_date"]).strip()[:10],
                payment_method=method,
                notes=row["notes"],
            )
        except ValidationError as exc:
            result.errors.append(f"Row {index}: {exc}")
            continue
        key = _fingerprint(
            expense.expense_date,
            expense.description,
            expense.category,
            expense.amount,
            expense.payment_method,
        )
        if key in seen:
            result.duplicates += 1
            continue
        seen.add(key)
        valid_rows.append(expense.__dict__)

    if valid_rows:
        result.added = manager.db.add_expenses_bulk(valid_rows)
    return result
