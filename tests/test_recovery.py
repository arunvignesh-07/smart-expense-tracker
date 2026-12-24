"""Tests for backup recovery: verified restore, safety backups, rollback, uploads.

Every test runs in a temporary data folder (autouse fixture in conftest.py).
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path

import pytest

import storage
from config import get_db_path
from database import Database, DatabaseError, check_database_file
from expense import ExpenseManager


def _add(manager: ExpenseManager, description: str, amount: float = 10.0) -> None:
    manager.add_expense(
        amount=amount,
        category="Food",
        description=description,
        expense_date=date(2026, 1, 5),
        payment_method="UPI",
    )


@pytest.fixture
def manager() -> ExpenseManager:
    manager = ExpenseManager(Database(get_db_path()))
    for i in range(3):
        _add(manager, f"Original {i}", 10 + i)
    manager.add_category("Travel")
    return manager


def _rows(path: Path) -> tuple[list, list]:
    with sqlite3.connect(path) as conn:
        expenses = conn.execute("SELECT * FROM expenses ORDER BY id").fetchall()
        categories = conn.execute("SELECT * FROM categories ORDER BY id").fetchall()
    return expenses, categories


# ---------------------------------------------------------------------- #
# Verification
# ---------------------------------------------------------------------- #
def test_fingerprint_detects_any_change(manager) -> None:
    before = check_database_file(get_db_path()).fingerprint
    assert before == check_database_file(get_db_path()).fingerprint  # stable
    manager.update_expense(
        1,
        amount=10.01,
        category="Food",
        description="Original 0",
        expense_date=date(2026, 1, 5),
        payment_method="UPI",
    )
    assert check_database_file(get_db_path()).fingerprint != before


def test_foreign_sqlite_file_is_rejected(tmp_path) -> None:
    other = tmp_path / "other.db"
    with sqlite3.connect(other) as conn:
        conn.execute("CREATE TABLE notes (id INTEGER, text TEXT)")
    check = check_database_file(other)
    assert not check.ok and "isn't a Smart Expense Tracker database" in check.error


def test_file_from_a_newer_app_version_is_rejected(manager, tmp_path) -> None:
    newer = tmp_path / "newer.db"
    manager.db.backup_to(newer)
    with sqlite3.connect(newer) as conn:
        conn.execute("PRAGMA user_version = 3")
    check = check_database_file(newer)
    assert not check.ok and "newer version" in check.error


def test_unexpected_table_layout_is_rejected(manager, tmp_path) -> None:
    changed = tmp_path / "changed.db"
    manager.db.backup_to(changed)
    with sqlite3.connect(changed) as conn:
        conn.execute("ALTER TABLE expenses ADD COLUMN extra TEXT")
    assert not check_database_file(changed).ok


# ---------------------------------------------------------------------- #
# Restore
# ---------------------------------------------------------------------- #
def test_restore_brings_back_the_exact_backup(manager) -> None:
    backup, _ = storage.create_backup(manager.db, now=datetime(2026, 12, 1, 9, 0, 0))
    saved_rows = _rows(backup.path)

    # Change the live data in every way: add, edit, delete, new category.
    _add(manager, "Added later", 99)
    manager.delete_expense(1)
    manager.add_category("Gifts")
    before_restore = _rows(get_db_path())

    result = storage.restore_backup(manager.db, backup.name, now=datetime(2026, 12, 2, 9, 0, 0))

    assert _rows(get_db_path()) == saved_rows  # every row, every column
    assert result.restored.expenses == 3
    assert "Travel" in manager.get_category_names()
    assert "Gifts" not in manager.get_category_names()
    # The data from just before the restore is kept in a verified safety backup.
    assert "-pre-restore" in result.safety_backup.name
    assert _rows(result.safety_backup.path) == before_restore
    assert backup.path.exists()  # the restored backup itself is kept


def test_restore_can_be_undone_with_the_safety_backup(manager) -> None:
    backup, _ = storage.create_backup(manager.db, now=datetime(2026, 12, 1, 9, 0, 0))
    _add(manager, "Keep me", 42)
    wanted = _rows(get_db_path())

    result = storage.restore_backup(manager.db, backup.name, now=datetime(2026, 12, 2, 9, 0, 0))
    storage.restore_backup(manager.db, result.safety_backup.name)

    assert _rows(get_db_path()) == wanted


def test_invalid_backup_is_refused_before_anything_changes(manager) -> None:
    storage.backups_dir().mkdir(parents=True, exist_ok=True)
    bad = storage.backups_dir() / "expenses-20260101-000000.db"
    bad.write_bytes(b"SQLite format 3\x00" + b"\x00" * 200)  # header only: corrupt
    before = _rows(get_db_path())

    with pytest.raises(storage.StorageError):
        storage.restore_backup(manager.db, bad.name)

    assert _rows(get_db_path()) == before
    assert not any("pre-restore" in b.name for b in storage.list_backups())


def test_no_restore_without_a_safety_backup(manager, monkeypatch) -> None:
    backup, _ = storage.create_backup(manager.db, now=datetime(2026, 12, 1, 9, 0, 0))
    _add(manager, "Unsaved elsewhere")
    before = _rows(get_db_path())

    def refuse(*args, **kwargs):
        raise storage.StorageError("disk full")

    monkeypatch.setattr(storage, "create_backup", refuse)
    with pytest.raises(storage.StorageError):
        storage.restore_backup(manager.db, backup.name)
    assert _rows(get_db_path()) == before


def test_failed_verification_rolls_back(manager, monkeypatch) -> None:
    backup, _ = storage.create_backup(manager.db, now=datetime(2026, 12, 1, 9, 0, 0))
    _add(manager, "Newest")
    before = _rows(get_db_path())

    real_check = storage.check_database_file
    calls = {"n": 0}

    def corrupt_after_restore(path):
        result = real_check(path)
        if Path(path) == get_db_path():
            calls["n"] += 1
            # Checks of the live DB: 1st = safety-backup source, 2nd = after the restore.
            if calls["n"] == 2:
                return storage.DatabaseFileCheck(ok=True, fingerprint="tampered")
        return result

    monkeypatch.setattr(storage, "check_database_file", corrupt_after_restore)
    with pytest.raises(storage.StorageError, match="put back exactly as it was"):
        storage.restore_backup(manager.db, backup.name, now=datetime(2026, 12, 2, 9, 0, 0))

    assert _rows(get_db_path()) == before


def test_failed_copy_rolls_back(manager, monkeypatch) -> None:
    backup, _ = storage.create_backup(manager.db, now=datetime(2026, 12, 1, 9, 0, 0))
    _add(manager, "Newest")
    before = _rows(get_db_path())
    real_restore = Database.restore_from
    calls = {"n": 0}

    def fail_first(self, source):
        calls["n"] += 1
        if calls["n"] == 1:
            raise DatabaseError("simulated failure")
        return real_restore(self, source)

    monkeypatch.setattr(Database, "restore_from", fail_first)
    with pytest.raises(storage.StorageError, match="put back exactly as it was"):
        storage.restore_backup(manager.db, backup.name, now=datetime(2026, 12, 2, 9, 0, 0))
    assert _rows(get_db_path()) == before


# ---------------------------------------------------------------------- #
# Uploaded backups
# ---------------------------------------------------------------------- #
def test_add_backup_file_then_restore_it(manager, tmp_path) -> None:
    exported = tmp_path / "from-other-device.db"
    manager.db.backup_to(exported)
    expected = _rows(exported)
    _add(manager, "Only on this device")

    info, check = storage.add_backup_file(exported.read_bytes())
    assert "-uploaded" in info.name and check.expenses == 3
    assert manager.count() == 4  # adding a backup file doesn't change current data

    storage.restore_backup(manager.db, info.name)
    assert _rows(get_db_path()) == expected


@pytest.mark.parametrize(
    "data",
    [b"", b"Date,Description\n2026-01-01,Lunch\n", b"SQLite format 3\x00" + b"\x00" * 100],
)
def test_bad_upload_is_rejected_and_nothing_is_kept(manager, data) -> None:
    with pytest.raises(storage.StorageError):
        storage.add_backup_file(data)
    assert storage.list_backups() == []
    assert not list(storage.backups_dir().glob("*.partial"))


def test_foreign_database_upload_is_rejected(manager, tmp_path) -> None:
    other = tmp_path / "other.db"
    with sqlite3.connect(other) as conn:
        conn.execute("CREATE TABLE notes (id INTEGER)")
    with pytest.raises(storage.StorageError, match="isn't a Smart Expense Tracker"):
        storage.add_backup_file(other.read_bytes())
    assert storage.list_backups() == []


def test_tagged_backups_are_managed_like_others(manager) -> None:
    result_backup, _ = storage.create_backup(manager.db, tag="pre-restore")
    assert storage.read_backup(result_backup.name)
    assert storage.inspect_backup(result_backup.name).expenses == 3
    storage.delete_backup(result_backup.name)
    assert storage.list_backups() == []


# ---------------------------------------------------------------------- #
# Reset Application
# ---------------------------------------------------------------------- #
def test_reset_deletes_expenses_and_keeps_everything_else(manager) -> None:
    import preferences
    import storage_alerts

    preferences.save(preferences.Preferences(accent="Teal", number_format="Indian"))
    storage_alerts.save_state(storage_alerts.AlertState("warning", "warning", "normal"))
    earlier, _ = storage.create_backup(manager.db, now=datetime(2026, 12, 1, 9, 0, 0))
    categories_before = _rows(get_db_path())[1]
    everything_before = _rows(get_db_path())

    result = storage.reset_financial_data(manager.db, now=datetime(2026, 12, 2, 9, 0, 0))

    assert result.deleted == 3
    assert manager.count() == 0
    assert _rows(get_db_path())[1] == categories_before  # incl. custom "Travel"
    assert preferences.load().accent == "Teal"
    assert storage_alerts.load_state().level == "warning"
    assert earlier.path.exists()  # existing backups are kept
    assert "-pre-reset" in result.safety_backup.name
    assert _rows(result.safety_backup.path) == everything_before


def test_reset_can_be_undone(manager) -> None:
    before = _rows(get_db_path())
    result = storage.reset_financial_data(manager.db)
    storage.restore_backup(manager.db, result.safety_backup.name)
    assert _rows(get_db_path()) == before


def test_no_reset_without_a_safety_backup(manager, monkeypatch) -> None:
    def refuse(*args, **kwargs):
        raise storage.StorageError("disk full")

    monkeypatch.setattr(storage, "create_backup", refuse)
    with pytest.raises(storage.StorageError):
        storage.reset_financial_data(manager.db)
    assert manager.count() == 3


def test_reset_rolls_back_if_the_result_is_wrong(manager, monkeypatch) -> None:
    before = _rows(get_db_path())
    # A delete that silently does nothing: the post-reset check must catch it.
    monkeypatch.setattr(Database, "delete_all_expenses", lambda self: 0)
    with pytest.raises(storage.StorageError, match="Reset failed.*put back exactly as it was"):
        storage.reset_financial_data(manager.db)
    assert _rows(get_db_path()) == before


def test_reset_rolls_back_after_a_partial_delete(manager, monkeypatch) -> None:
    before = _rows(get_db_path())

    def partial_then_fail(self):
        with self.connect() as conn:  # commits: simulates damage outside one transaction
            conn.execute("DELETE FROM expenses WHERE id = 1")
        raise DatabaseError("simulated failure")

    monkeypatch.setattr(Database, "delete_all_expenses", partial_then_fail)
    with pytest.raises(storage.StorageError, match="put back exactly as it was"):
        storage.reset_financial_data(manager.db)
    assert _rows(get_db_path()) == before
