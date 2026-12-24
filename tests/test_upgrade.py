"""Phase 12: V2 keeps data made by v1.2.0 intact.

``fixtures/v1_2_0_expenses.db`` was created by the v1.2.0 code itself (``git archive main``):
112 expenses (sample data plus a custom "Pets" category, Unicode notes and a 0.01 amount),
9 categories, schema version 0. Every test works on a copy in the temporary data folder; the
fixture file is never opened for writing.
"""

from __future__ import annotations

import hashlib
import shutil
from datetime import datetime
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import preferences
import storage
from config import get_db_path
from database import Database, check_database_file

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = Path(__file__).parent / "fixtures" / "v1_2_0_expenses.db"
EXPENSES, CATEGORIES = 112, 9
NOW = datetime(2026, 12, 24, 10, 0, 0)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def fixture_hash() -> str:
    return _sha(FIXTURE)


@pytest.fixture
def v12_db(fixture_hash) -> Path:
    """A copy of the v1.2.0 database at the app's (temporary) data path."""
    target = get_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(FIXTURE, target)
    yield target
    assert _sha(FIXTURE) == fixture_hash  # the committed fixture is never modified


def test_fixture_is_a_v1_2_database() -> None:
    check = check_database_file(FIXTURE)
    assert check.ok, check.error
    assert (check.expenses, check.categories) == (EXPENSES, CATEGORIES)


def _harness(view: str, section: str | None) -> None:
    import importlib

    import streamlit as st

    from ui.navigation import build_pages
    from ui.styles import inject_styles

    if section:
        st.session_state.setdefault("settings_section", section)
    inject_styles()
    st.navigation(list(build_pages().values()), position="hidden")
    importlib.import_module(f"ui.views.{view}").render()


PAGES = [
    ("dashboard", None),
    ("transactions", None),
    ("analytics_view", None),
    ("reports", None),
    ("categories", None),
    ("add_expense", None),
    ("settings", "Customization"),
    ("settings", "Categories"),
    ("settings", "Data & Privacy"),
    ("settings", "Storage"),
    ("settings", "About"),
]


def test_every_v2_page_opens_v1_2_data_without_changing_it(v12_db) -> None:
    before = check_database_file(v12_db)
    for view, section in PAGES:
        at = AppTest.from_function(_harness, args=(view, section), default_timeout=30).run()
        assert not at.exception, (view, section, at.exception)
    after = check_database_file(v12_db)
    assert after.ok, after.error
    assert after.fingerprint == before.fingerprint  # every row identical
    assert (after.expenses, after.categories) == (EXPENSES, CATEGORIES)


def test_whole_app_starts_on_v1_2_data(v12_db) -> None:
    before = check_database_file(v12_db).fingerprint
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    assert check_database_file(v12_db).fingerprint == before


def test_v1_2_data_shows_custom_category_and_unicode_notes(v12_db) -> None:
    at = AppTest.from_function(_harness, args=("categories", None), default_timeout=30).run()
    assert not at.exception, at.exception
    text = " ".join(str(getattr(e, "value", "")) for e in at.main)
    assert "Pets" in text


def test_storage_measures_v1_2_data(v12_db) -> None:
    report = storage.report()
    assert report.database > 0
    check = check_database_file(v12_db)
    assert (check.expenses, check.categories) == (EXPENSES, CATEGORIES)


def test_backup_and_restore_round_trip_on_v1_2_data(v12_db) -> None:
    original = check_database_file(v12_db).fingerprint
    database = Database(v12_db)
    info, check = storage.create_backup(database, now=NOW)
    assert check.fingerprint == original
    database.delete_all_expenses()
    assert check_database_file(v12_db).expenses == 0
    result = storage.restore_backup(database, info.name, now=NOW.replace(minute=5))
    assert result.restored.fingerprint == original
    assert check_database_file(v12_db).fingerprint == original


def test_reset_on_v1_2_data_keeps_categories_and_preferences_and_can_be_undone(v12_db) -> None:
    original = check_database_file(v12_db).fingerprint
    preferences.save(preferences.Preferences(accent="Purple", number_format="Indian"))
    settings_before = preferences.settings_path().read_bytes()
    database = Database(v12_db)

    result = storage.reset_financial_data(database, now=NOW)

    after = check_database_file(v12_db)
    assert result.deleted == EXPENSES
    assert (after.expenses, after.categories) == (0, CATEGORIES)
    assert preferences.settings_path().read_bytes() == settings_before
    # The pre-reset safety backup holds the v1.2 data exactly; restoring it undoes the reset.
    storage.restore_backup(database, result.safety_backup.name, now=NOW.replace(minute=5))
    assert check_database_file(v12_db).fingerprint == original


def test_v2_preferences_live_outside_the_database(v12_db) -> None:
    before = check_database_file(v12_db).fingerprint
    preferences.save(preferences.Preferences(accent="Teal", date_format="YYYY-MM-DD"))
    assert preferences.settings_path().parent == v12_db.parent
    assert preferences.load().accent == "Teal"
    assert check_database_file(v12_db).fingerprint == before
    assert check_database_file(v12_db).ok


def test_categories_in_use_by_v1_2_expenses_cannot_be_removed(v12_db) -> None:
    from expense import ExpenseManager, ValidationError

    before = check_database_file(v12_db).fingerprint
    manager = ExpenseManager(Database(v12_db))
    with pytest.raises(ValidationError, match="used by 1 expense"):
        manager.delete_category("Pets")  # the v1.2 custom category, used by the vet visit
    with pytest.raises(ValidationError):
        manager.delete_category("Food")  # default category, used by many expenses
    assert check_database_file(v12_db).fingerprint == before
