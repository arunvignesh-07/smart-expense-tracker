"""Tests for storage measurement, on-device backups and temporary cleanup.

Every test runs in a temporary data folder (see the autouse fixture in
``conftest.py``), so the real database is never touched.
"""

from __future__ import annotations

import hashlib
from datetime import date, datetime
from pathlib import Path

import pytest

import preferences
import storage
from config import get_db_path
from database import Database, check_database_file
from expense import ExpenseManager


@pytest.fixture
def manager() -> ExpenseManager:
    manager = ExpenseManager(Database(get_db_path()))
    for i in range(5):
        manager.add_expense(
            amount=10 + i,
            category="Food",
            description=f"Item {i}",
            expense_date=date(2026, 1, 1 + i),
            payment_method="UPI",
        )
    return manager


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------- #
# Measurement
# ---------------------------------------------------------------------- #
def test_report_measures_real_file_sizes(manager) -> None:
    preferences.save(preferences.Preferences(accent="Teal"))
    report = storage.report()
    assert report.database == get_db_path().stat().st_size > 0
    assert report.settings == preferences.settings_path().stat().st_size > 0
    assert report.backups == [] and report.temporary == []
    assert report.total == report.database + report.settings


def test_report_counts_sqlite_side_files(manager) -> None:
    journal = Path(f"{get_db_path()}-journal")
    journal.write_bytes(b"x" * 100)
    try:
        assert storage.report().database == get_db_path().stat().st_size + 100
    finally:
        journal.unlink()


def test_report_ignores_unrelated_files_in_the_folder(manager) -> None:
    (storage.data_dir() / "someone-elses-file.bin").write_bytes(b"x" * 5000)
    report = storage.report()
    assert report.total == report.database  # the unrelated file isn't counted


def test_disk_usage_only_where_measurable(monkeypatch) -> None:
    assert storage.disk_usage() is not None  # tests run as "server"
    for runtime in ("desktop", "android", "web"):
        monkeypatch.setattr(storage, "RUNTIME", runtime)
        assert storage.disk_usage() is None


@pytest.mark.parametrize(
    ("size", "text"),
    [(0, "0 bytes"), (900, "900 bytes"), (1536, "1.5 KB"), (5 * 1024**2, "5.0 MB")],
)
def test_human_size(size, text) -> None:
    assert storage.human_size(size) == text


# ---------------------------------------------------------------------- #
# Backups
# ---------------------------------------------------------------------- #
def test_create_backup_is_a_verified_copy(manager) -> None:
    before = _sha(get_db_path())
    info, check = storage.create_backup(manager.db)

    assert info.path.parent == storage.backups_dir()
    assert storage.BACKUP_PATTERN.match(info.name)
    assert check.ok and check.expenses == 5
    assert check_database_file(info.path).expenses == 5
    assert _sha(get_db_path()) == before  # the live database is only read
    assert not list(storage.backups_dir().glob("*.partial"))
    assert [b.name for b in storage.list_backups()] == [info.name]


def test_backup_never_overwrites_an_existing_file(manager) -> None:
    now = datetime(2026, 12, 24, 10, 0, 0)
    first, _ = storage.create_backup(manager.db, now=now)
    first_hash = _sha(first.path)
    manager.add_expense(
        amount=1,
        category="Food",
        description="Later",
        expense_date=date(2026, 2, 1),
        payment_method="Cash",
    )
    second, check = storage.create_backup(manager.db, now=now)  # same timestamp

    assert second.name != first.name
    assert _sha(first.path) == first_hash
    assert check.expenses == 6


def test_backup_of_a_damaged_database_is_refused(tmp_path) -> None:
    broken = tmp_path / "isolated" / "expenses.db"
    broken.parent.mkdir(parents=True, exist_ok=True)
    broken.write_bytes(b"this is not a database")
    with pytest.raises(storage.StorageError):
        storage.create_backup(_db_at(broken))
    assert storage.list_backups() == []
    assert not list(storage.backups_dir().glob("*.partial"))
    assert broken.read_bytes() == b"this is not a database"


def _db_at(path: Path) -> Database:
    """A Database object pointing at ``path`` without initialising the file."""
    db = Database.__new__(Database)
    db.db_path = path
    return db


def test_read_and_delete_backup(manager) -> None:
    info, _ = storage.create_backup(manager.db)
    assert storage.read_backup(info.name) == info.path.read_bytes()
    storage.delete_backup(info.name)
    assert storage.list_backups() == []
    assert manager.count() == 5


@pytest.mark.parametrize(
    "name", ["expenses.db", "../expenses.db", "settings.json", "expenses-1.db", "x.partial"]
)
def test_only_backup_files_can_be_read_or_deleted(manager, name) -> None:
    with pytest.raises(storage.StorageError):
        storage.delete_backup(name)
    with pytest.raises(storage.StorageError):
        storage.read_backup(name)
    assert get_db_path().exists()


# ---------------------------------------------------------------------- #
# Temporary data
# ---------------------------------------------------------------------- #
def test_clear_temporary_files_keeps_everything_else(manager) -> None:
    preferences.save(preferences.Preferences(accent="Rose"))
    backup, _ = storage.create_backup(manager.db)
    journal = Path(f"{get_db_path()}-journal")
    journal.write_bytes(b"j" * 10)
    tmp_settings = preferences.settings_path().with_name("settings.json.tmp")
    tmp_settings.write_bytes(b"t" * 30)
    partial = storage.backups_dir() / "expenses-20260101-000000.db.partial"
    partial.write_bytes(b"p" * 70)
    keep = {p: _sha(p) for p in (get_db_path(), journal, preferences.settings_path(), backup.path)}

    assert storage.report().temporary_total == 100
    assert storage.clear_temporary_files() == 100

    assert not tmp_settings.exists() and not partial.exists()
    for path, digest in keep.items():
        assert _sha(path) == digest
    assert manager.count() == 5
    assert preferences.load().accent == "Rose"
    journal.unlink(missing_ok=True)  # SQLite itself discards an invalid journal


def test_clear_temporary_files_with_nothing_to_clear(manager) -> None:
    assert storage.clear_temporary_files() == 0
