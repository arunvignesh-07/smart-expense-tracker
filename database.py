"""SQLite data-access layer.

This is the ONLY module that writes SQL. Every query uses parameter
placeholders (``?``) instead of string formatting, which protects against
SQL injection: SQLite treats the values strictly as data, never as code.

Validation of user input lives in ``expense.py``; this module assumes it
receives clean values and only adds database-level safety nets
(``CHECK`` constraints, ``UNIQUE`` indexes).
"""

from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from config import DEFAULT_CATEGORIES

# Columns a caller may sort by. Column names cannot be sent as ``?``
# parameters, so we only allow names from this fixed list.
SORTABLE_COLUMNS = {"expense_date", "amount", "category", "created_at"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    is_default  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS expenses (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    amount          REAL    NOT NULL CHECK (amount > 0),
    category        TEXT    NOT NULL,
    description     TEXT    NOT NULL,
    notes           TEXT    NOT NULL DEFAULT '',
    expense_date    TEXT    NOT NULL,
    payment_method  TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,
    updated_at      TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses (expense_date);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses (category);
"""


class DatabaseError(Exception):
    """Raised when a database operation fails."""


@dataclass(frozen=True)
class DatabaseFileCheck:
    """Result of inspecting a database file without modifying it."""

    ok: bool
    expenses: int = 0
    categories: int = 0
    error: str = ""
    fingerprint: str = ""  # SHA-256 of every row; equal fingerprints = identical data


def _connect_readonly(path: Path) -> sqlite3.Connection:
    """Open an existing database read-only; never creates or changes the file."""
    if not Path(path).is_file():
        raise DatabaseError(f"No database file at {path}")
    return sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)


# The schema this version of the app reads and writes. ``PRAGMA user_version``
# is 0 because versioned migrations don't exist yet; a file with a higher
# version comes from a newer app and is refused rather than guessed at.
SCHEMA_VERSION = 0
EXPECTED_COLUMNS = {
    "expenses": {
        "id",
        "amount",
        "category",
        "description",
        "notes",
        "expense_date",
        "payment_method",
        "created_at",
        "updated_at",
    },
    "categories": {"id", "name", "is_default", "created_at"},
}


def _schema_problem(conn: sqlite3.Connection) -> str:
    """Why this database doesn't match the app's schema ('' if it does)."""
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version > SCHEMA_VERSION:
        return f"it comes from a newer version of the app (data format {version})"
    for table, expected in EXPECTED_COLUMNS.items():
        # Table names come from the fixed dict above, never from user input.
        columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        if not columns:
            return f"it has no '{table}' table, so it isn't a Smart Expense Tracker database"
        if columns != expected:
            return f"its '{table}' table has an unexpected layout"
    return ""


def check_database_file(path: str | Path) -> DatabaseFileCheck:
    """Check integrity, schema and row counts of a database file, read-only."""
    try:
        with closing(_connect_readonly(Path(path))) as conn:
            result = conn.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                return DatabaseFileCheck(ok=False, error=f"Integrity check failed: {result}")
            problem = _schema_problem(conn)
            if problem:
                return DatabaseFileCheck(ok=False, error=f"This file can't be used: {problem}.")
            expenses = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
            categories = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
            fingerprint = _fingerprint(conn)
    except (sqlite3.Error, DatabaseError) as exc:
        return DatabaseFileCheck(ok=False, error=str(exc))
    return DatabaseFileCheck(
        ok=True, expenses=int(expenses), categories=int(categories), fingerprint=fingerprint
    )


def _fingerprint(conn: sqlite3.Connection) -> str:
    """Hash every row of both tables in a fixed order (by id, sorted columns)."""
    digest = hashlib.sha256()
    for table, columns in EXPECTED_COLUMNS.items():
        cols = ", ".join(sorted(columns))  # fixed names from EXPECTED_COLUMNS
        digest.update(table.encode())
        for row in conn.execute(f"SELECT {cols} FROM {table} ORDER BY id"):
            digest.update(repr(tuple(row)).encode())
    return digest.hexdigest()


def _now() -> str:
    """Current local time as an ISO-8601 string (seconds precision)."""
    return datetime.now().isoformat(timespec="seconds")


class Database:
    """Small wrapper around a SQLite database file."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    # ------------------------------------------------------------------ #
    # Connection handling
    # ------------------------------------------------------------------ #
    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection, commit on success, roll back on error.

        ``@contextmanager`` lets callers write ``with db.connect() as conn:``
        and be sure the connection is always closed, even after an error.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # rows behave like dictionaries
        try:
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(str(exc)) from exc
        finally:
            conn.close()

    def initialize(self) -> None:
        """Create tables (if missing) and seed the default categories."""
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            timestamp = _now()
            conn.executemany(
                "INSERT OR IGNORE INTO categories (name, is_default, created_at) VALUES (?, 1, ?)",
                [(name, timestamp) for name in DEFAULT_CATEGORIES],
            )

    # ------------------------------------------------------------------ #
    # Expenses
    # ------------------------------------------------------------------ #
    def add_expense(
        self,
        amount: float,
        category: str,
        description: str,
        expense_date: date,
        payment_method: str,
        notes: str = "",
    ) -> int:
        """Insert an expense and return its new ID."""
        timestamp = _now()
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO expenses (amount, category, description, notes,
                                      expense_date, payment_method,
                                      created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    amount,
                    category,
                    description,
                    notes,
                    expense_date.isoformat(),
                    payment_method,
                    timestamp,
                    timestamp,
                ),
            )
            return int(cursor.lastrowid)

    def add_expenses_bulk(self, rows: Sequence[dict[str, Any]]) -> int:
        """Insert many expenses in one transaction; returns the count."""
        timestamp = _now()
        params = [
            (
                row["amount"],
                row["category"],
                row["description"],
                row.get("notes", ""),
                row["expense_date"].isoformat(),
                row["payment_method"],
                timestamp,
                timestamp,
            )
            for row in rows
        ]
        with self.connect() as conn:
            conn.executemany(
                """
                INSERT INTO expenses (amount, category, description, notes,
                                      expense_date, payment_method,
                                      created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                params,
            )
        return len(params)

    def get_expense(self, expense_id: int) -> dict[str, Any] | None:
        """Return one expense as a dict, or ``None`` if it doesn't exist."""
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
        return dict(row) if row else None

    def get_all_expenses(self) -> list[dict[str, Any]]:
        """Return every expense, newest first."""
        return self.search_expenses()

    def search_expenses(
        self,
        search_text: str = "",
        categories: Sequence[str] = (),
        payment_methods: Sequence[str] = (),
        start_date: date | None = None,
        end_date: date | None = None,
        sort_by: str = "expense_date",
        descending: bool = True,
    ) -> list[dict[str, Any]]:
        """Return expenses matching all of the given filters.

        The WHERE clause is assembled from fixed SQL fragments; the
        user-supplied values only ever go into the ``params`` list.
        """
        if sort_by not in SORTABLE_COLUMNS:
            raise ValueError(f"Cannot sort by '{sort_by}'")

        clauses: list[str] = []
        params: list[Any] = []

        if search_text.strip():
            clauses.append("(description LIKE ? OR notes LIKE ?)")
            pattern = f"%{search_text.strip()}%"
            params += [pattern, pattern]
        if categories:
            placeholders = ", ".join("?" for _ in categories)
            clauses.append(f"category IN ({placeholders})")
            params += list(categories)
        if payment_methods:
            placeholders = ", ".join("?" for _ in payment_methods)
            clauses.append(f"payment_method IN ({placeholders})")
            params += list(payment_methods)
        if start_date:
            clauses.append("expense_date >= ?")
            params.append(start_date.isoformat())
        if end_date:
            clauses.append("expense_date <= ?")
            params.append(end_date.isoformat())

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        direction = "DESC" if descending else "ASC"
        query = f"SELECT * FROM expenses {where} ORDER BY {sort_by} {direction}, id {direction}"
        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def update_expense(
        self,
        expense_id: int,
        amount: float,
        category: str,
        description: str,
        expense_date: date,
        payment_method: str,
        notes: str = "",
    ) -> bool:
        """Update an expense. Returns ``True`` if a row was changed."""
        with self.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE expenses
                SET amount = ?, category = ?, description = ?, notes = ?,
                    expense_date = ?, payment_method = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    amount,
                    category,
                    description,
                    notes,
                    expense_date.isoformat(),
                    payment_method,
                    _now(),
                    expense_id,
                ),
            )
            return cursor.rowcount > 0

    def delete_expense(self, expense_id: int) -> bool:
        """Delete an expense. Returns ``True`` if a row was removed."""
        with self.connect() as conn:
            cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            return cursor.rowcount > 0

    def delete_all_expenses(self) -> int:
        """Remove every expense; returns how many were deleted."""
        with self.connect() as conn:
            cursor = conn.execute("DELETE FROM expenses")
            return cursor.rowcount

    def count_expenses(self) -> int:
        with self.connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0])

    # ------------------------------------------------------------------ #
    # Backup
    # ------------------------------------------------------------------ #
    def backup_to(self, dest: str | Path) -> None:
        """Copy the whole database into a NEW file at ``dest``.

        Uses SQLite's online backup API, so the copy is a consistent snapshot
        even while the app is open. The source is opened read-only, and an
        existing ``dest`` is refused rather than overwritten.
        """
        dest = Path(dest)
        if dest.exists():
            raise DatabaseError(f"Backup target already exists: {dest}")
        try:
            with closing(_connect_readonly(self.db_path)) as src:
                with closing(sqlite3.connect(dest)) as dst:
                    src.backup(dst)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Backup failed: {exc}") from exc

    def restore_from(self, source: str | Path) -> None:
        """Replace this database's contents with those of ``source``.

        Uses SQLite's backup API in reverse: the copy runs inside one SQLite
        transaction on the live database, so an error part-way leaves the
        live database as it was. ``source`` is opened read-only. Callers must
        verify ``source`` and take a safety backup first (see ``storage``).
        """
        try:
            with closing(_connect_readonly(Path(source))) as src:
                with closing(sqlite3.connect(self.db_path)) as dst:
                    src.backup(dst)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Restore failed: {exc}") from exc

    # ------------------------------------------------------------------ #
    # Categories
    # ------------------------------------------------------------------ #
    def get_categories(self) -> list[dict[str, Any]]:
        """Return categories: defaults first (in seeded order), then custom A-Z."""
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, name, is_default, created_at FROM categories "
                "ORDER BY is_default DESC, "
                "CASE WHEN is_default = 1 THEN id END, name COLLATE NOCASE"
            ).fetchall()
        return [dict(row) for row in rows]

    def category_exists(self, name: str) -> bool:
        with self.connect() as conn:
            row = conn.execute("SELECT 1 FROM categories WHERE name = ?", (name,)).fetchone()
        return row is not None

    def add_category(self, name: str) -> int:
        """Insert a custom category and return its ID."""
        with self.connect() as conn:
            cursor = conn.execute(
                "INSERT INTO categories (name, is_default, created_at) VALUES (?, 0, ?)",
                (name, _now()),
            )
            return int(cursor.lastrowid)

    def delete_category(self, name: str) -> bool:
        """Delete a custom category (default ones are protected)."""
        with self.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM categories WHERE name = ? AND is_default = 0",
                (name,),
            )
            return cursor.rowcount > 0

    def count_expenses_in_category(self, name: str) -> int:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM expenses WHERE category = ? COLLATE NOCASE",
                (name,),
            ).fetchone()
        return int(row[0])
