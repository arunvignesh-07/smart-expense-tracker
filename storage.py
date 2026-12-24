"""Storage measurement, on-device backups and temporary-file cleanup.

Everything here measures real files; nothing is estimated or hard-coded.
Only files this app owns are counted, never everything in the folder,
because ``EXPENSE_DB_PATH`` may point into a folder shared with other files:

* the database (``expenses.db``) and SQLite's own side files
  (``-journal``, ``-wal``, ``-shm``), which are never deleted here;
* ``settings.json`` (preferences) and ``app_state.json`` (alert state);
* ``backups/expenses-*.db`` (on-device backups made by this module);
* temporary leftovers from interrupted writes (``*.tmp``, ``*.partial``).

Device-wide disk space is reported only where Python can measure it for
real (the development server). Under Pyodide (Windows and Android apps) the
file system reports placeholder numbers, so they are never shown.
"""

from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import preferences
from config import RUNTIME, get_db_path
from database import Database, DatabaseError, DatabaseFileCheck, check_database_file

BACKUP_DIRNAME = "backups"
APP_STATE_FILENAME = "app_state.json"
# expenses-YYYYMMDD-HHMMSS[-tag][-N].db; tags mark automatic and uploaded backups.
BACKUP_TAGS = ("pre-restore", "pre-reset", "uploaded")
BACKUP_PATTERN = re.compile(
    r"^expenses-\d{8}-\d{6}(-(pre-restore|pre-reset|uploaded))?(-\d+)?\.db$"
)
SQLITE_HEADER = b"SQLite format 3\x00"
SQLITE_SIDE_FILES = ("-journal", "-wal", "-shm")


class StorageError(Exception):
    """A storage action failed; the message is safe to show to the user."""


@dataclass(frozen=True)
class FileInfo:
    path: Path
    size: int
    modified: datetime

    @property
    def name(self) -> str:
        return self.path.name


@dataclass(frozen=True)
class DiskUsage:
    total: int
    free: int


@dataclass(frozen=True)
class StorageReport:
    database: int  # expenses.db plus SQLite side files
    settings: int  # settings.json + app_state.json
    backups: list[FileInfo]
    temporary: list[FileInfo]
    disk: DiskUsage | None  # only where it can be measured for real

    @property
    def backups_total(self) -> int:
        return sum(b.size for b in self.backups)

    @property
    def temporary_total(self) -> int:
        return sum(t.size for t in self.temporary)

    @property
    def total(self) -> int:
        return self.database + self.settings + self.backups_total + self.temporary_total


# ---------------------------------------------------------------------- #
# Locations
# ---------------------------------------------------------------------- #
def data_dir() -> Path:
    return get_db_path().parent


def backups_dir() -> Path:
    return data_dir() / BACKUP_DIRNAME


def _info(path: Path) -> FileInfo | None:
    try:
        stat = path.stat()
    except OSError:
        return None
    return FileInfo(path, stat.st_size, datetime.fromtimestamp(stat.st_mtime))


def _size(path: Path) -> int:
    info = _info(path)
    return info.size if info else 0


# ---------------------------------------------------------------------- #
# Measurement
# ---------------------------------------------------------------------- #
def list_backups() -> list[FileInfo]:
    """On-device backups, newest first."""
    folder = backups_dir()
    if not folder.is_dir():
        return []
    found = [_info(p) for p in folder.iterdir() if BACKUP_PATTERN.match(p.name)]
    return sorted((f for f in found if f), key=lambda f: f.name, reverse=True)


def temporary_files() -> list[FileInfo]:
    """Leftovers from interrupted writes by this app. Never database files."""
    folder = preferences.settings_path().parent
    candidates = [
        folder / f"{preferences.SETTINGS_FILENAME}.tmp",
        folder / f"{APP_STATE_FILENAME}.tmp",
    ]
    if backups_dir().is_dir():
        candidates += [p for p in backups_dir().iterdir() if p.name.endswith(".partial")]
    found = [_info(p) for p in candidates if p.is_file()]
    return [f for f in found if f]


def disk_usage() -> DiskUsage | None:
    """Real device disk figures, or ``None`` where they can't be measured."""
    if RUNTIME != "server":
        return None  # Pyodide's virtual file system reports placeholder values
    folder = data_dir()
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent  # the data folder may not have been created yet
    try:
        usage = shutil.disk_usage(folder)
    except OSError:
        return None
    return DiskUsage(total=usage.total, free=usage.free)


def report() -> StorageReport:
    db = get_db_path()
    database = _size(db) + sum(_size(Path(f"{db}{suffix}")) for suffix in SQLITE_SIDE_FILES)
    return StorageReport(
        database=database,
        settings=_size(preferences.settings_path())
        + _size(preferences.settings_path().with_name(APP_STATE_FILENAME)),
        backups=list_backups(),
        temporary=temporary_files(),
        disk=disk_usage(),
    )


# ---------------------------------------------------------------------- #
# Backups
# ---------------------------------------------------------------------- #
def _new_backup_path(now: datetime, tag: str = "") -> Path:
    """A backup name that doesn't exist yet; existing files are never reused."""
    stem = f"expenses-{now:%Y%m%d-%H%M%S}" + (f"-{tag}" if tag else "")
    candidate = backups_dir() / f"{stem}.db"
    counter = 1
    while candidate.exists():
        candidate = backups_dir() / f"{stem}-{counter}.db"
        counter += 1
    return candidate


def create_backup(
    database: Database, now: datetime | None = None, tag: str = ""
) -> tuple[FileInfo, DatabaseFileCheck]:
    """Copy the database to ``backups/`` and verify the copy.

    The copy is written to a ``.partial`` file, checked (integrity, schema,
    and a fingerprint of every row must match the live database), and only
    then renamed into place.
    A failed backup leaves nothing behind except, at worst, a ``.partial``
    file that "Clear temporary data" removes.
    """
    backups_dir().mkdir(parents=True, exist_ok=True)
    final = _new_backup_path(now or datetime.now(), tag)
    partial = final.with_name(final.name + ".partial")
    try:
        source = check_database_file(database.db_path)
        if not source.ok:
            raise StorageError(f"The database can't be backed up: {source.error}")
        database.backup_to(partial)
        copy = check_database_file(partial)
        if not copy.ok:
            raise StorageError(f"The backup copy failed verification: {copy.error}")
        if copy.fingerprint != source.fingerprint:
            raise StorageError("The backup copy doesn't match the database; it was discarded.")
        os.replace(partial, final)
    except (DatabaseError, OSError) as exc:
        raise StorageError(f"Backup failed: {exc}") from exc
    finally:
        if partial.exists():
            partial.unlink()
    info = _info(final)
    assert info is not None
    return info, copy


def _backup_path(name: str) -> Path:
    """Resolve a backup by name, refusing anything that isn't one of ours."""
    if not BACKUP_PATTERN.match(name):
        raise StorageError(f"Not a backup file: {name}")
    path = backups_dir() / name
    if not path.is_file():
        raise StorageError(f"Backup not found: {name}")
    return path


@dataclass(frozen=True)
class RestoreResult:
    restored: DatabaseFileCheck  # what the database now contains
    safety_backup: FileInfo  # the data as it was just before the restore


def restore_backup(database: Database, name: str, now: datetime | None = None) -> RestoreResult:
    """Replace the live database with an on-device backup, safely.

    1. The backup is verified (integrity, schema) before anything changes.
    2. A verified safety backup of the current data is made ("pre-restore").
       If that fails, nothing is restored.
    3. The backup is copied in with SQLite's transactional backup API.
    4. The result must match the backup's fingerprint exactly; otherwise the
       safety backup is copied back and an error is raised.
    """
    source_path = _backup_path(name)
    source = check_database_file(source_path)
    if not source.ok:
        raise StorageError(f"This backup can't be restored. {source.error}")

    safety, _ = create_backup(database, now=now, tag="pre-restore")
    try:
        database.restore_from(source_path)
        result = check_database_file(database.db_path)
        if not result.ok or result.fingerprint != source.fingerprint:
            raise StorageError("the restored data didn't match the backup")
    except (StorageError, DatabaseError) as exc:
        _roll_back(database, safety, exc)
    return RestoreResult(restored=result, safety_backup=safety)


def _roll_back(
    database: Database, safety: FileInfo, cause: Exception, action: str = "Restore"
) -> None:
    """Put the earlier data back after a failed restore or reset, then raise."""
    expected = check_database_file(safety.path)
    try:
        database.restore_from(safety.path)
        back = check_database_file(database.db_path)
        rolled_back = back.ok and back.fingerprint == expected.fingerprint
    except DatabaseError:
        rolled_back = False
    if rolled_back:
        raise StorageError(
            f"{action} failed ({cause}). Your data was put back exactly as it was. "
            f"A copy is also kept in backup {safety.name}."
        ) from cause
    raise StorageError(
        f"{action} failed ({cause}) and your previous data couldn't be put back automatically. "
        f"It is safe in backup {safety.name}: restore that backup to recover it."
    ) from cause


@dataclass(frozen=True)
class ResetResult:
    deleted: int  # expenses removed
    safety_backup: FileInfo  # everything as it was just before the reset


def reset_financial_data(database: Database, now: datetime | None = None) -> ResetResult:
    """Delete every expense, keeping categories, preferences and backups.

    1. A verified safety backup ("pre-reset") is made first; if that fails,
       nothing is deleted.
    2. All expenses are deleted in a single SQLite transaction.
    3. The result is checked: no expenses left and categories unchanged.
       Otherwise the safety backup is copied back.

    Only ever called from an explicit, confirmed user action.
    """
    safety, before = create_backup(database, now=now, tag="pre-reset")
    try:
        deleted = database.delete_all_expenses()
        after = check_database_file(database.db_path)
        if not after.ok or after.expenses != 0 or after.categories != before.categories:
            raise StorageError("the database wasn't in the expected state after the reset")
    except (StorageError, DatabaseError) as exc:
        _roll_back(database, safety, exc, action="Reset")
    return ResetResult(deleted=deleted, safety_backup=safety)


def add_backup_file(data: bytes, now: datetime | None = None) -> tuple[FileInfo, DatabaseFileCheck]:
    """Store an uploaded backup (e.g. downloaded earlier or from another device).

    It is checked before being kept; it never replaces any existing file and
    doesn't touch the live database. Restoring it is a separate, explicit step.
    """
    if not data.startswith(SQLITE_HEADER):
        raise StorageError("That file isn't a Smart Expense Tracker backup (.db).")
    backups_dir().mkdir(parents=True, exist_ok=True)
    final = _new_backup_path(now or datetime.now(), "uploaded")
    partial = final.with_name(final.name + ".partial")
    try:
        partial.write_bytes(data)
        check = check_database_file(partial)
        if not check.ok:
            raise StorageError(f"That file can't be used as a backup. {check.error}")
        os.replace(partial, final)
    except OSError as exc:
        raise StorageError(f"Couldn't store the backup: {exc}") from exc
    finally:
        if partial.exists():
            partial.unlink()
    info = _info(final)
    assert info is not None
    return info, check


def inspect_backup(name: str) -> DatabaseFileCheck:
    """Contents of a backup (read-only), for showing before a restore."""
    return check_database_file(_backup_path(name))


def read_backup(name: str) -> bytes:
    return _backup_path(name).read_bytes()


def delete_backup(name: str) -> None:
    """Delete one on-device backup (never the live database)."""
    path = _backup_path(name)
    if path.resolve() == get_db_path().resolve():  # defence in depth
        raise StorageError("Refusing to delete the live database.")
    path.unlink()


# ---------------------------------------------------------------------- #
# Temporary data
# ---------------------------------------------------------------------- #
def clear_temporary_files() -> int:
    """Delete temporary leftovers; returns bytes freed.

    Only files listed by ``temporary_files()`` are removed. Expenses,
    categories, preferences, backups and SQLite's own journal files are
    never touched.
    """
    freed = 0
    for item in temporary_files():
        try:
            item.path.unlink()
            freed += item.size
        except OSError:
            continue
    return freed


_STORAGE_FULL_HINTS = ("full", "no space", "disk i/o", "quota")


def save_failure_message(exc: Exception) -> str:
    """User-facing text for a failed save; the user's input is kept by the caller."""
    text = str(exc)
    if any(hint in text.lower() for hint in _STORAGE_FULL_HINTS):
        return (
            "There isn't enough storage space to save this. Your entry is still here: "
            "free up space (for example, delete old backups in Settings → Storage) "
            "and try again."
        )
    return f"Couldn't save: {text}. Your entry is still here, so you can try again."


def human_size(num_bytes: int) -> str:
    """1536 -> '1.5 KB'. Uses 1024-based units, like file managers."""
    size = float(num_bytes)
    for unit in ("bytes", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{int(size)} bytes" if unit == "bytes" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
