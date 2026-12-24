"""Storage warning levels and alert state (spec §4).

Usage is measured against ``config.STORAGE_BUDGET_BYTES``, a fixed budget
for the app's own files (not the device's storage, which the Windows and
Android apps can't measure).

Levels: normal below 75 %, warning from 75 %, critical from 90 %. Once
raised, a warning clears only when usage drops below 70 % (hysteresis), so
the alert doesn't flicker around the threshold.

Alert behaviour:
* a new alert fires only when the level *rises* (normal → warning →
  critical), never again for the same level on later refreshes or restarts;
* a dismissed banner stays hidden until the level rises again;
* returning to normal resets everything.

The state lives in ``app_state.json`` beside the database. It is separate
from ``settings.json`` (preferences) and is written only when it changes.
Nothing here ever deletes data.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass
from pathlib import Path

import config
import storage
from config import get_db_path

log = logging.getLogger(__name__)

STATE_FILENAME = storage.APP_STATE_FILENAME
LEVELS = ("normal", "warning", "critical")
_RANK = {level: i for i, level in enumerate(LEVELS)}


@dataclass(frozen=True)
class AlertState:
    level: str = "normal"  # level at the last check
    notified: str = "normal"  # highest level the user has been alerted about
    dismissed: str = "normal"  # highest level whose banner the user dismissed


@dataclass(frozen=True)
class StorageStatus:
    level: str
    used: int
    budget: int
    new_alert: bool  # the level just rose: show an alert now
    show_banner: bool  # a banner is due and hasn't been dismissed

    @property
    def percent(self) -> float:
        return 100.0 * self.used / self.budget if self.budget else 0.0


def classify(percent: float, previous: str = "normal") -> str:
    """Level for ``percent`` of the budget, with recovery hysteresis."""
    if percent >= config.STORAGE_CRITICAL_PCT:
        return "critical"
    if percent >= config.STORAGE_WARNING_PCT:
        return "warning"
    if previous != "normal" and percent >= config.STORAGE_RECOVERY_PCT:
        return "warning"  # not yet recovered
    return "normal"


# ---------------------------------------------------------------------- #
# State file
# ---------------------------------------------------------------------- #
def state_path() -> Path:
    return get_db_path().parent / STATE_FILENAME


def load_state() -> AlertState:
    """Read the alert state; anything missing or invalid means 'normal'."""
    try:
        raw = json.loads(state_path().read_text(encoding="utf-8")).get("storage_alert", {})
        values = {k: raw[k] for k in ("level", "notified", "dismissed") if raw.get(k) in _RANK}
        return AlertState(**values)
    except (OSError, ValueError, AttributeError) as exc:
        if not isinstance(exc, FileNotFoundError):
            log.warning("Ignoring unreadable alert state: %s", exc)
        return AlertState()


def save_state(state: AlertState) -> None:
    """Atomic write (temp file + rename). Failures are logged, never raised:
    losing alert state must not break the app."""
    path = state_path()
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps({"storage_alert": asdict(state)}, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        log.warning("Couldn't save alert state: %s", exc)


# ---------------------------------------------------------------------- #
# Checking
# ---------------------------------------------------------------------- #
def next_state(previous: AlertState, level: str) -> tuple[AlertState, bool]:
    """Pure transition function: the new state, and whether to alert now."""
    if level == "normal":
        return AlertState(), False
    new_alert = _RANK[level] > _RANK[previous.notified]
    notified = level  # follows the level up (alert) and down (no alert)
    dismissed = LEVELS[min(_RANK[previous.dismissed], _RANK[level])]
    return AlertState(level=level, notified=notified, dismissed=dismissed), new_alert


def check(used_bytes: int | None = None) -> StorageStatus:
    """Measure, update the persisted state and report what to show.

    Safe to call on every rerun: it alerts only on a rise in level and
    writes the state file only when something changed.
    """
    used = storage.report().total if used_bytes is None else used_bytes
    budget = config.STORAGE_BUDGET_BYTES
    previous = load_state()
    level = classify(100.0 * used / budget if budget else 0.0, previous.level)
    state, new_alert = next_state(previous, level)
    if state != previous:
        save_state(state)
    show_banner = level != "normal" and _RANK[state.dismissed] < _RANK[level]
    return StorageStatus(level, used, budget, new_alert, show_banner)


def dismiss(level: str) -> None:
    """Hide the banner for ``level`` until usage rises to a higher level."""
    state = load_state()
    if level in _RANK and _RANK[level] > _RANK[state.dismissed]:
        save_state(AlertState(state.level, state.notified, level))


def message(status: StorageStatus) -> str:
    used = storage.human_size(status.used)
    budget = storage.human_size(status.budget)
    if status.level == "critical":
        return (
            f"Storage almost full: {used} of the app's {budget} budget used "
            f"({status.percent:.0f}%). Download and delete old backups in Settings → Storage."
        )
    return (
        f"Storage is getting full: {used} of the app's {budget} budget used "
        f"({status.percent:.0f}%). You can review backups in Settings → Storage."
    )
