"""Headless UI tests using Streamlit's built-in ``AppTest`` runner.

These render each page in-process (no browser) against a temporary
database and check that nothing crashes and the key workflows work.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from database import Database
from expense import ExpenseManager
from sample_data import generate_sample_expenses

VIEWS = [
    "dashboard",
    "add_expense",
    "transactions",
    "analytics_view",
    "reports",
    "categories",
    "settings",
]


def _harness(view: str) -> None:
    """Runs inside AppTest: register navigation, then render one view."""
    import importlib

    import streamlit as st

    from ui.navigation import build_pages
    from ui.styles import inject_styles

    inject_styles()
    st.navigation(list(build_pages().values()), position="hidden")
    importlib.import_module(f"ui.views.{view}").render()


@pytest.fixture
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "ui_test.db"
    monkeypatch.setenv("EXPENSE_DB_PATH", str(path))
    return path


def _run(view: str) -> AppTest:
    return AppTest.from_function(_harness, args=(view,), default_timeout=30).run()


def _seed(path: Path) -> ExpenseManager:
    manager = ExpenseManager(Database(path))
    manager.db.add_expenses_bulk(generate_sample_expenses(days=90))
    return manager


@pytest.mark.parametrize("view", VIEWS)
def test_pages_render_with_empty_database(db_path, view) -> None:
    at = _run(view)
    assert not at.exception, at.exception


@pytest.mark.parametrize("view", VIEWS)
def test_pages_render_with_data(db_path, view) -> None:
    _seed(db_path)
    at = _run(view)
    assert not at.exception, at.exception


def test_app_entrypoint_runs(db_path) -> None:
    at = AppTest.from_file(str(Path(__file__).parent.parent / "app.py"), default_timeout=30).run()
    assert not at.exception, at.exception


def test_add_expense_form_saves(db_path) -> None:
    at = _run("add_expense")
    at.number_input[0].set_value(349.0)
    at.text_input[0].input("Pizza night")
    at.selectbox[0].select("Food")
    at.button[0].click().run()
    assert not at.exception
    stored = ExpenseManager(Database(db_path)).list_expenses()
    assert stored["description"].tolist() == ["Pizza night"]
    assert stored["amount"].tolist() == [349.0]


def test_add_expense_form_shows_validation_error(db_path) -> None:
    at = _run("add_expense")
    at.button[0].click().run()  # nothing filled in
    assert at.error, "expected a validation error message"
    assert "Amount must be" in at.error[0].value
    assert ExpenseManager(Database(db_path)).count() == 0


def test_transactions_search_filters_results(db_path) -> None:
    manager = ExpenseManager(Database(db_path))
    for text in ("Train ticket", "Coffee"):
        manager.add_expense(
            amount=10,
            category="Food",
            description=text,
            expense_date=date(2026, 1, 5),
            payment_method="Cash",
        )
    at = _run("transactions")
    at.text_input(key="txn_search").input("coffee").run()
    assert not at.exception
    assert len(at.dataframe[0].value) == 1


SETTINGS_SECTIONS = ["Customization", "Categories", "Data & Privacy", "Storage", "About"]


def _settings(section: str) -> AppTest:
    at = _run("settings")
    at.segmented_control(key="settings_section").set_value(section).run()
    assert not at.exception, at.exception
    return at


@pytest.mark.parametrize("section", SETTINGS_SECTIONS)
@pytest.mark.parametrize("with_data", [False, True])
def test_settings_sections_render(db_path, section, with_data) -> None:
    if with_data:
        _seed(db_path)
    _settings(section)


def test_settings_opens_on_customization(db_path) -> None:
    at = _run("settings")
    assert at.segmented_control(key="settings_section").value == "Customization"


def test_settings_add_category_keeps_section(db_path) -> None:
    at = _settings("Categories")
    at.text_input(key="new_category").input("Travel")
    next(b for b in at.button if b.label == "Add category").click().run()
    assert not at.exception
    assert "Travel" in ExpenseManager(Database(db_path)).get_category_names()
    assert at.segmented_control(key="settings_section").value == "Categories"


def _sample_button(at: AppTest):
    return next(b for b in at.button if b.label == "Load sample data")


def test_load_sample_data_on_empty_database(db_path) -> None:
    at = _settings("Data & Privacy")
    assert not _sample_button(at).disabled
    _sample_button(at).click().run()
    assert ExpenseManager(Database(db_path)).count() > 50


def test_load_sample_data_needs_confirmation_when_data_exists(db_path) -> None:
    manager = _seed(db_path)
    before = manager.count()
    at = _settings("Data & Privacy")
    assert _sample_button(at).disabled
    at.checkbox(key="confirm_sample").check().run()
    _sample_button(at).click().run()
    assert manager.count() > before


def _reset_ready(db_path, phrase: str = "DELETE ALL DATA") -> AppTest:
    at = _settings("Data & Privacy")
    at.text_input(key="reset_confirm_text").input(phrase).run()
    assert not at.exception, at.exception
    return at


@pytest.mark.parametrize("phrase", ["", "DELETE", "delete all data", "DELETE ALL"])
def test_reset_needs_the_exact_phrase(db_path, phrase) -> None:
    manager = _seed(db_path)
    at = _reset_ready(db_path, phrase)
    assert at.button(key="reset_open").disabled
    assert manager.count() > 0


def test_reset_is_disabled_without_expenses(db_path) -> None:
    at = _reset_ready(db_path)
    assert at.button(key="reset_open").disabled


def test_reset_explains_what_is_deleted_and_kept(db_path) -> None:
    manager = _seed(db_path)
    at = _settings("Data & Privacy")
    text = " ".join(m.value for m in at.markdown)
    assert f"{manager.count():,} expenses" in text
    assert "Kept:" in text and "categories" in text and "backup" in text


def test_reset_full_flow_with_final_confirmation(db_path) -> None:
    import preferences
    import storage

    manager = _seed(db_path)
    manager.add_category("Travel")
    preferences.save(preferences.Preferences(accent="Rose"), db_path.parent / "settings.json")
    count = manager.count()

    at = _reset_ready(db_path)
    _click(at, "reset_open")
    assert manager.count() == count  # nothing deleted until the final confirmation
    _click(at, "reset_final")

    assert manager.count() == 0
    assert "Travel" in manager.get_category_names()
    assert preferences.load(db_path.parent / "settings.json").accent == "Rose"
    safety = [b for b in storage.list_backups() if "pre-reset" in b.name]
    assert len(safety) == 1
    assert storage.inspect_backup(safety[0].name).expenses == count


def test_reset_cancel_deletes_nothing(db_path) -> None:
    manager = _seed(db_path)
    count = manager.count()
    at = _reset_ready(db_path)
    _click(at, "reset_open")
    _click(at, "reset_cancel")
    assert manager.count() == count


def test_about_shows_version_and_runtime(db_path) -> None:
    import config

    at = _settings("About")
    html = " ".join(h.value for h in at.html)
    assert config.APP_VERSION in html
    assert "Development server" in html


# ---------------------------------------------------------------------- #
# Customization preferences (settings.json)
# ---------------------------------------------------------------------- #
def _prefs_file(db_path: Path) -> Path:
    return db_path.parent / "settings.json"


def test_customization_saves_preferences(db_path) -> None:
    import preferences

    at = _settings("Customization")
    at.radio(key="pref_accent").set_value("Purple")
    at.radio(key="pref_number_format").set_value("Indian")
    at.radio(key="pref_dashboard_layout").set_value("Compact")
    at.toggle(key="pref_compact_mode").set_value(True)
    next(b for b in at.button if b.label == "Save preferences").click().run()
    assert not at.exception, at.exception

    saved = preferences.load(_prefs_file(db_path))
    assert saved.accent == "Purple"
    assert saved.number_format == "Indian"
    assert saved.dashboard_layout == "Compact"
    assert saved.compact_mode is True
    # Survives a "restart": a fresh app run shows the saved values.
    at = _settings("Customization")
    assert at.radio(key="pref_accent").value == "Purple"


def test_customization_restore_defaults(db_path) -> None:
    import preferences

    preferences.save(preferences.Preferences(accent="Teal"), _prefs_file(db_path))
    at = _settings("Customization")
    next(b for b in at.button if b.label == "Restore defaults").click().run()
    assert not at.exception, at.exception
    assert preferences.load(_prefs_file(db_path)) == preferences.DEFAULTS


def test_unsaved_changes_are_not_persisted(db_path) -> None:
    at = _settings("Customization")
    at.radio(key="pref_accent").set_value("Rose").run()
    assert not _prefs_file(db_path).exists()


def test_corrupt_settings_file_does_not_break_the_app(db_path) -> None:
    _prefs_file(db_path).parent.mkdir(parents=True, exist_ok=True)
    _prefs_file(db_path).write_text("{broken", encoding="utf-8")
    _seed(db_path)
    for view in VIEWS:
        assert not _run(view).exception


def _dashboard_text(at: AppTest) -> str:
    return " ".join(h.value for h in at.html)


def test_dashboard_compact_layout_keeps_core_items(db_path) -> None:
    import preferences

    _seed(db_path)
    at = _run("dashboard")
    assert "Daily spending" in _dashboard_text(at)

    preferences.save(preferences.Preferences(dashboard_layout="Compact"), _prefs_file(db_path))
    at = _run("dashboard")
    assert not at.exception
    text = _dashboard_text(at)
    for core in ("Total spent", "This month", "Avg. daily spend", "Top category"):
        assert core in text
    assert "Monthly spending" in text and "By category" in text
    assert "Daily spending" not in text


def test_number_format_preference_applies_to_amounts(db_path) -> None:
    import preferences
    from ui.components import money

    assert money(1234567, 0).endswith("1,234,567")
    preferences.save(preferences.Preferences(number_format="Indian"), _prefs_file(db_path))
    assert money(1234567, 0).endswith("12,34,567")
    assert money(-1500, 0).startswith("-")


def test_charts_use_the_accent_colour(db_path) -> None:
    import analytics
    import preferences
    from ui import charts

    manager = _seed(db_path)
    trend = analytics.monthly_trend(manager.list_expenses())
    preferences.save(preferences.Preferences(accent="Teal"), _prefs_file(db_path))
    fig = charts.monthly_bars(trend)
    assert preferences.ACCENTS["Teal"] in list(fig.data[0].marker.color)


# ---------------------------------------------------------------------- #
# Storage management
# ---------------------------------------------------------------------- #
def _click(at: AppTest, key: str) -> AppTest:
    at.button(key=key).click().run()
    assert not at.exception, at.exception
    return at


def test_storage_shows_real_figures(db_path) -> None:
    import storage

    _seed(db_path)
    at = _settings("Storage")
    text = " ".join(h.value for h in at.html)
    assert storage.human_size(storage.report().database) in text
    assert "expenses" in text
    assert at.progress, "disk usage is measurable on the dev server"


def test_storage_create_download_and_delete_backup(db_path) -> None:
    import hashlib

    import storage

    manager = _seed(db_path)
    count = manager.count()
    at = _settings("Storage")
    # Taken after startup: initialising the DB on launch (v1.2 behaviour) bumps
    # SQLite's change counter even though no rows change.
    before = hashlib.sha256(db_path.read_bytes()).hexdigest()

    at = _click(at, "backup_create")
    backups = storage.list_backups()
    assert len(backups) == 1
    assert at.segmented_control(key="settings_section").value == "Storage"
    assert at.get("download_button"), "a download button for the backup is shown"

    delete = at.button(key="backup_delete")
    assert delete.disabled
    at.checkbox(key="backup_confirm_delete").check().run()
    _click(at, "backup_delete")
    assert storage.list_backups() == []
    assert manager.count() == count
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == before


def test_storage_clear_temporary_data(db_path) -> None:
    import storage

    manager = _seed(db_path)
    leftover = db_path.parent / "settings.json.tmp"
    leftover.write_text("{}", encoding="utf-8")
    at = _settings("Storage")
    assert not at.button(key="temp_clear").disabled
    _click(at, "temp_clear")
    assert not leftover.exists()
    assert storage.report().temporary == []
    assert manager.count() > 50


# ---------------------------------------------------------------------- #
# Storage warnings
# ---------------------------------------------------------------------- #
@pytest.fixture
def storage_at(db_path, monkeypatch):
    """Seed data and shrink the budget so real usage is at about 80 %."""
    import config
    import storage

    _seed(db_path)
    monkeypatch.setattr(config, "STORAGE_BUDGET_BYTES", int(storage.report().total / 0.8))
    return db_path


def test_dashboard_banner_can_be_dismissed(storage_at) -> None:
    at = _run("dashboard")
    assert not at.exception, at.exception
    assert at.warning and "Storage is getting full" in at.warning[0].value
    _click(at, "storage_banner_dismiss")
    assert not at.warning
    assert not _run("dashboard").warning  # stays dismissed on later visits


def test_dashboard_has_no_banner_when_storage_is_healthy(db_path) -> None:
    _seed(db_path)
    at = _run("dashboard")
    assert not at.warning and not at.error


def test_storage_alert_toast_appears_once(storage_at) -> None:
    app = str(Path(__file__).parent.parent / "app.py")
    at = AppTest.from_file(app, default_timeout=30).run()
    assert not at.exception, at.exception
    assert any("Storage is getting full" in t.value for t in at.toast)
    at = AppTest.from_file(app, default_timeout=30).run()  # e.g. after a restart
    assert not any("Storage" in t.value for t in at.toast)


def test_settings_storage_shows_the_app_budget(storage_at) -> None:
    at = _settings("Storage")
    budget_bar = at.progress[0]  # the first bar is the app budget
    assert 79 <= budget_bar.value <= 81
    assert "used (" in budget_bar.proto.text
    assert at.warning and "app's" in at.warning[0].value


def test_add_expense_keeps_input_when_storage_is_full(db_path, monkeypatch) -> None:
    from database import DatabaseError

    def full(*args, **kwargs):
        raise DatabaseError("database or disk is full")

    monkeypatch.setattr(ExpenseManager, "add_expense", full)
    at = _run("add_expense")
    at.number_input[0].set_value(349.0)
    at.text_input[0].input("Pizza night")
    at.button[0].click().run()
    assert not at.exception, at.exception
    assert "enough storage space" in at.error[0].value
    assert at.text_input[0].value == "Pizza night"  # the user's input is kept
    assert at.number_input[0].value == 349.0


# ---------------------------------------------------------------------- #
# Backup recovery
# ---------------------------------------------------------------------- #
def test_restore_needs_typed_confirmation_and_restores(db_path) -> None:
    import storage

    manager = _seed(db_path)
    original = manager.count()
    at = _click(_settings("Storage"), "backup_create")
    manager.delete_all_expenses()

    at = _settings("Storage")
    assert at.button(key="backup_restore").disabled
    at.text_input(key="backup_confirm_restore").input("restore").run()  # wrong case
    assert at.button(key="backup_restore").disabled
    at.text_input(key="backup_confirm_restore").input("RESTORE").run()
    _click(at, "backup_restore")

    assert manager.count() == original
    assert any("pre-restore" in b.name for b in storage.list_backups())


def test_upload_backup_file_adds_it_without_changing_data(db_path, tmp_path) -> None:
    import storage

    manager = _seed(db_path)
    exported = tmp_path / "exported.db"
    manager.db.backup_to(exported)
    manager.delete_all_expenses()

    at = _settings("Storage")
    # AppTest can't drive st.file_uploader, so exercise the same call the button makes.
    info, check = storage.add_backup_file(exported.read_bytes())
    assert check.expenses > 50 and manager.count() == 0
    at = _settings("Storage")
    assert at.selectbox(key="backup_choice").value == info.name
    assert any("Contains" in c.value for c in at.caption)


# ---------------------------------------------------------------------- #
# Desktop navigation (spec §2.1)
# ---------------------------------------------------------------------- #
APP = str(Path(__file__).parent.parent / "app.py")


def _page_registry() -> None:
    """Runs inside AppTest: report every registered page's title and visibility."""
    import json

    import streamlit as st

    from ui.navigation import build_pages

    pages = build_pages()
    st.navigation(list(pages.values()), position="hidden")
    st.code(json.dumps({k: [p.title, p._visibility] for k, p in pages.items()}))


def test_navigation_lists_only_real_destinations(db_path) -> None:
    import json

    at = AppTest.from_function(_page_registry, default_timeout=30).run()
    assert not at.exception, at.exception
    pages = json.loads(at.code[0].value)
    titles = {title for title, _ in pages.values()}
    assert titles == {
        "Dashboard",
        "Add Expense",
        "Transactions",
        "Analytics",
        "Reports",
        "Categories",
        "Settings",
    }
    # Deferred / excluded features have no (decorative) entries.
    for missing in ("Budgets", "Recurring", "Savings", "Payment Methods", "Profile", "Logout"):
        assert not any(missing in t for t in titles)
    assert pages["add"][1] == "hidden"  # reached via the header action instead
    assert all(vis == "visible" for key, (_, vis) in pages.items() if key != "add")


def test_header_add_expense_action_opens_the_form(db_path) -> None:
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception, at.exception
    at.button(key="header_add").click().run()
    assert not at.exception, at.exception
    assert any("Add expense" in h.value for h in at.html)  # the add page's header
    assert not [b for b in at.button if b.key == "header_add"]  # hidden on its own page


def _bottom_nav(at: AppTest) -> list[tuple[str, str]]:
    nav = at.container(key="bottom_nav")
    return [(link.proto.label, link.proto.page) for link in nav.page_link]


def _nav_keys(at: AppTest) -> set[str]:
    return {b.key for b in at.container if b.key and b.key.startswith("bn_")}


def test_bottom_nav_has_the_four_primary_destinations(db_path) -> None:
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception, at.exception
    assert _bottom_nav(at) == [
        ("Dashboard", ""),
        ("Transactions", "transactions"),
        ("Analytics", "analytics"),
        ("Settings", "settings"),
    ]
    # Only the current page is marked, so CSS can highlight it.
    assert _nav_keys(at) == {
        "bn_on_dashboard",
        "bn_off_transactions",
        "bn_off_analytics",
        "bn_off_settings",
    }


def test_bottom_nav_marker_follows_the_current_page(db_path) -> None:
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="header_add").click().run()
    assert not at.exception, at.exception
    # Add expense isn't a bottom-nav item: nothing is marked, and it stays reachable.
    assert not any(key.startswith("bn_on_") for key in _nav_keys(at))
    assert len(_bottom_nav(at)) == 4


def test_drawer_auto_close_script_only_closes_an_overlaying_sidebar() -> None:
    from ui import styles

    script = styles._DRAWER_SCRIPT
    assert "stSidebarCollapseButton" in script
    # Only an overlaying sidebar (drawer) is closed; a docked desktop sidebar stays open.
    assert "getBoundingClientRect().left >= sidebar.getBoundingClientRect().right" in script


def test_categories_page_shows_usage_including_unused(db_path) -> None:
    manager = _seed(db_path)
    manager.add_category("Travel")
    at = _run("categories")
    assert not at.exception, at.exception
    text = " ".join(h.value for h in at.html)
    assert "Travel" in text and "0 expenses" in text
    for name in manager.get_category_names():
        assert name in text


def test_categories_page_can_add_a_category(db_path) -> None:
    at = _run("categories")
    at.text_input(key="new_category").input("Gifts")
    next(b for b in at.button if b.label == "Add category").click().run()
    assert not at.exception
    assert "Gifts" in ExpenseManager(Database(db_path)).get_category_names()


def test_sidebar_preference_is_saved(db_path) -> None:
    import preferences

    at = _settings("Customization")
    at.radio(key="pref_sidebar").set_value("Collapsed")
    next(b for b in at.button if b.label == "Save preferences").click().run()
    saved = preferences.load(db_path.parent / "settings.json")
    assert saved.sidebar == "Collapsed" and saved.sidebar_state == "collapsed"
    at = AppTest.from_file(APP, default_timeout=30).run()  # app starts with it applied
    assert not at.exception, at.exception
