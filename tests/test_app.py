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

VIEWS = ["dashboard", "add_expense", "transactions", "analytics_view", "reports", "settings"]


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


def test_settings_add_category_and_load_sample(db_path) -> None:
    at = _run("settings")
    at.text_input[0].input("Travel")
    at.button[0].click().run()
    manager = ExpenseManager(Database(db_path))
    assert "Travel" in manager.get_category_names()

    at = _run("settings")
    next(b for b in at.button if b.label == "Load sample data").click().run()
    assert manager.count() > 50
