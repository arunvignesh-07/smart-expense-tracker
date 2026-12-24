"""Tests for user preferences (settings.json) and how the UI applies them."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

import preferences
from database import Database
from expense import ExpenseManager
from preferences import DEFAULTS, Preferences, group_digits
from ui.styles import preference_css


@pytest.fixture
def prefs_path(tmp_path: Path) -> Path:
    return tmp_path / "settings.json"


# ---------------------------------------------------------------------- #
# Storage
# ---------------------------------------------------------------------- #
def test_missing_file_gives_defaults(prefs_path) -> None:
    assert preferences.load(prefs_path) == DEFAULTS
    assert not prefs_path.exists()  # loading never creates the file


def test_save_and_load_round_trip(prefs_path) -> None:
    chosen = Preferences(
        accent="Purple",
        font_size="Large",
        compact_mode=True,
        animations=False,
        dashboard_layout="Compact",
        date_format="YYYY-MM-DD",
        number_format="Indian",
    )
    preferences.save(chosen, prefs_path)
    assert preferences.load(prefs_path) == chosen
    assert not prefs_path.with_name("settings.json.tmp").exists()


def test_settings_file_sits_beside_the_database(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("EXPENSE_DB_PATH", str(tmp_path / "somewhere" / "expenses.db"))
    assert preferences.settings_path() == tmp_path / "somewhere" / "settings.json"


@pytest.mark.parametrize("content", ["{not json", "", "[1, 2]", '"text"', "null"])
def test_corrupt_file_falls_back_to_defaults(prefs_path, content) -> None:
    prefs_path.write_text(content, encoding="utf-8")
    assert preferences.load(prefs_path) == DEFAULTS


def test_invalid_values_fall_back_per_field(prefs_path) -> None:
    prefs_path.write_text(
        json.dumps(
            {
                "accent": "Teal",  # valid, kept
                "font_size": "Huge",  # invalid
                "compact_mode": "yes",  # wrong type
                "number_format": "Indian",  # valid, kept
                "unknown_key": 1,  # ignored
            }
        ),
        encoding="utf-8",
    )
    loaded = preferences.load(prefs_path)
    assert loaded.accent == "Teal"
    assert loaded.number_format == "Indian"
    assert loaded.font_size == DEFAULTS.font_size
    assert loaded.compact_mode is DEFAULTS.compact_mode


def test_load_sees_changes_made_by_save(prefs_path) -> None:
    preferences.save(Preferences(accent="Rose"), prefs_path)
    assert preferences.load(prefs_path).accent == "Rose"
    preferences.save(Preferences(accent="Green"), prefs_path)
    assert preferences.load(prefs_path).accent == "Green"


def test_saving_preferences_never_touches_the_database(tmp_path) -> None:
    db_path = tmp_path / "expenses.db"
    manager = ExpenseManager(Database(db_path))
    manager.add_expense(
        amount=99.5,
        category="Food",
        description="Lunch",
        expense_date=date(2026, 1, 2),
        payment_method="UPI",
    )
    before = hashlib.sha256(db_path.read_bytes()).hexdigest()

    preferences.save(Preferences(accent="Purple"), tmp_path / "settings.json")
    preferences.save(DEFAULTS, tmp_path / "settings.json")

    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == before
    assert manager.count() == 1


# ---------------------------------------------------------------------- #
# Formatting
# ---------------------------------------------------------------------- #
@pytest.mark.parametrize(
    ("value", "decimals", "indian", "expected"),
    [
        (0, 2, True, "0.00"),
        (999, 0, True, "999"),
        (1000, 0, True, "1,000"),
        (123456, 0, True, "1,23,456"),
        (1234567.891, 2, True, "12,34,567.89"),
        (123456789, 0, True, "12,34,56,789"),
        (-123456.5, 1, True, "-1,23,456.5"),
        (1234567.891, 2, False, "1,234,567.89"),
        (-1000, 0, False, "-1,000"),
        (-0.001, 2, True, "0.00"),  # no "-0.00"
    ],
)
def test_group_digits(value, decimals, indian, expected) -> None:
    assert group_digits(value, decimals, indian) == expected


def test_date_formats() -> None:
    day = date(2026, 3, 31)
    assert Preferences(date_format="DD/MM/YYYY").format_date(day) == "31/03/2026"
    assert Preferences(date_format="MM/DD/YYYY").format_date(day) == "03/31/2026"
    assert Preferences(date_format="YYYY-MM-DD").format_date(day) == "2026-03-31"


def test_defaults_keep_the_v1_number_format() -> None:
    assert DEFAULTS.format_number(1234567, 0) == "1,234,567"


# ---------------------------------------------------------------------- #
# CSS
# ---------------------------------------------------------------------- #
def test_preference_css() -> None:
    css = preference_css(DEFAULTS)
    assert "font-size: 16px" in css
    assert preferences.ACCENTS["Blue"] in css
    assert "animation: none" not in css

    css = preference_css(
        Preferences(accent="Rose", font_size="Small", compact_mode=True, animations=False)
    )
    assert "font-size: 14px" in css
    assert preferences.ACCENTS["Rose"] in css
    assert "animation: none !important" in css
    assert "stVerticalBlock" in css  # compact spacing


def test_sidebar_states_map_to_streamlit_values() -> None:
    assert DEFAULTS.sidebar_state == "auto"
    assert Preferences(sidebar="Expanded").sidebar_state == "expanded"
    assert Preferences(sidebar="Collapsed").sidebar_state == "collapsed"


def test_invalid_sidebar_value_falls_back(prefs_path) -> None:
    prefs_path.write_text(json.dumps({"sidebar": "Floating"}), encoding="utf-8")
    assert preferences.load(prefs_path).sidebar == "Automatic"
