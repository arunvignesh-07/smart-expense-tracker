"""Tests for storage warning levels, alert state and save-failure messages."""

from __future__ import annotations

import pytest

import config
import storage
import storage_alerts as alerts
from database import DatabaseError

MB = 1024 * 1024
BUDGET = config.STORAGE_BUDGET_BYTES


def _used(pct: float) -> int:
    return int(BUDGET * pct / 100)


@pytest.mark.parametrize(
    ("pct", "previous", "expected"),
    [
        (0, "normal", "normal"),
        (74.9, "normal", "normal"),
        (75, "normal", "warning"),
        (89.9, "normal", "warning"),
        (90, "normal", "critical"),
        (120, "normal", "critical"),
        # Hysteresis: a raised warning clears only below 70 %.
        (72, "warning", "warning"),
        (72, "critical", "warning"),
        (70, "warning", "warning"),
        (69.9, "warning", "normal"),
        (72, "normal", "normal"),
        (80, "critical", "warning"),
    ],
)
def test_classify(pct, previous, expected) -> None:
    assert alerts.classify(pct, previous) == expected


def test_budget_is_200_mb() -> None:
    assert BUDGET == 200 * MB


def test_alerts_fire_only_when_the_level_rises() -> None:
    sequence = [
        (10, "normal", False),
        (76, "warning", True),  # crossed into warning
        (78, "warning", False),  # same level: no repeat
        (91, "critical", True),  # escalated
        (95, "critical", False),
        (80, "warning", False),  # de-escalated: no new alert
        (72, "warning", False),  # still above the 70 % recovery line
        (60, "normal", False),  # recovered: state resets
        (76, "warning", True),  # a new episode alerts again
    ]
    for pct, level, alerted in sequence:
        status = alerts.check(_used(pct))
        assert (status.level, status.new_alert) == (level, alerted), pct


def test_state_survives_a_restart() -> None:
    assert alerts.check(_used(80)).new_alert
    # A "restart" re-reads the state file: the same level doesn't alert again.
    assert alerts.load_state().notified == "warning"
    assert not alerts.check(_used(80)).new_alert


def test_dismissed_banner_stays_hidden_until_the_level_rises() -> None:
    status = alerts.check(_used(80))
    assert status.show_banner
    alerts.dismiss("warning")
    assert not alerts.check(_used(82)).show_banner
    status = alerts.check(_used(92))
    assert status.show_banner and status.new_alert  # escalation re-shows it
    alerts.dismiss("critical")
    assert not alerts.check(_used(80)).show_banner  # dropping back stays dismissed
    alerts.check(_used(50))  # recovered
    assert alerts.check(_used(80)).show_banner  # a new episode shows it again


def test_state_file_is_written_only_on_change() -> None:
    alerts.check(_used(10))
    assert not alerts.state_path().exists()  # normal from the start: nothing to save
    alerts.check(_used(80))
    mtime = alerts.state_path().stat().st_mtime_ns
    alerts.check(_used(81))
    assert alerts.state_path().stat().st_mtime_ns == mtime


@pytest.mark.parametrize("content", ["{broken", "[]", '{"storage_alert": {"level": "huge"}}'])
def test_corrupt_state_is_treated_as_normal(content) -> None:
    alerts.state_path().parent.mkdir(parents=True, exist_ok=True)
    alerts.state_path().write_text(content, encoding="utf-8")
    assert alerts.load_state() == alerts.AlertState()
    assert alerts.check(_used(80)).new_alert


def test_state_file_is_counted_and_its_temp_file_cleared() -> None:
    alerts.check(_used(80))
    assert storage.report().settings == alerts.state_path().stat().st_size
    leftover = alerts.state_path().with_name("app_state.json.tmp")
    leftover.write_text("{}", encoding="utf-8")
    assert storage.clear_temporary_files() == 2
    assert alerts.state_path().exists()


def test_check_measures_real_storage_by_default(tmp_path) -> None:
    status = alerts.check()
    assert status.used == storage.report().total
    assert status.level == "normal"


def test_messages_name_the_app_budget() -> None:
    warning = alerts.message(alerts.check(_used(80)))
    assert "160.0 MB of the app's 200.0 MB budget" in warning
    critical = alerts.message(alerts.check(_used(95)))
    assert critical.startswith("Storage almost full")


@pytest.mark.parametrize(
    ("error", "storage_full"),
    [
        ("database or disk is full", True),
        ("disk I/O error", True),
        ("QuotaExceededError", True),
        ("UNIQUE constraint failed", False),
    ],
)
def test_save_failure_message(error, storage_full) -> None:
    text = storage.save_failure_message(DatabaseError(error))
    assert ("enough storage space" in text) == storage_full
    assert "still here" in text
