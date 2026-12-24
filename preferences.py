"""User preferences, stored as JSON in ``settings.json`` next to the database.

Preferences are deliberately kept out of SQLite, so changing them never
touches financial data or the database schema. The file lives in the same
persistent data folder as ``expenses.db``:

* Windows app: ``%APPDATA%\\Smart Expense Tracker\\data\\settings.json``
* Android app: ``/home/pyodide/data/settings.json`` (kept in the app's storage)
* Dev server:  ``data/settings.json`` (or beside ``EXPENSE_DB_PATH``)

A missing, unreadable or corrupt file never stops the app: every invalid
value falls back to its default.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, fields
from datetime import date
from pathlib import Path

from config import get_db_path

log = logging.getLogger(__name__)

SETTINGS_FILENAME = "settings.json"

# Accent name -> hex colour. Each is readable on both light and dark backgrounds.
ACCENTS: dict[str, str] = {
    "Blue": "#2f84e6",
    "Purple": "#7c5cff",
    "Green": "#2f9e44",
    "Orange": "#f07030",
    "Rose": "#e64980",
    "Teal": "#12a594",
}

FONT_SIZES: dict[str, int] = {"Small": 14, "Medium": 16, "Large": 18}  # root size in px

DASHBOARD_LAYOUTS = ("Default", "Compact")

# How the sidebar opens. Streamlit doesn't tell Python when the user collapses
# the sidebar, so the state is a saved choice rather than tracked automatically.
SIDEBAR_STATES: dict[str, str] = {
    "Automatic": "auto",  # expanded on wide screens, collapsed on phones
    "Expanded": "expanded",
    "Collapsed": "collapsed",
}

# Display name -> (strftime pattern, Streamlit widget/column pattern).
DATE_FORMATS: dict[str, tuple[str, str]] = {
    "DD/MM/YYYY": ("%d/%m/%Y", "DD/MM/YYYY"),
    "MM/DD/YYYY": ("%m/%d/%Y", "MM/DD/YYYY"),
    "YYYY-MM-DD": ("%Y-%m-%d", "YYYY-MM-DD"),
}

NUMBER_FORMATS = ("Indian", "International")  # 12,34,567 vs 1,234,567


@dataclass(frozen=True)
class Preferences:
    accent: str = "Blue"
    font_size: str = "Medium"
    compact_mode: bool = False
    animations: bool = True
    dashboard_layout: str = "Default"
    date_format: str = "DD/MM/YYYY"
    number_format: str = "International"  # v1.2 behaviour; Indian is opt-in
    sidebar: str = "Automatic"

    # -- derived values ------------------------------------------------ #
    @property
    def accent_hex(self) -> str:
        return ACCENTS[self.accent]

    @property
    def sidebar_state(self) -> str:
        """Value for ``st.set_page_config(initial_sidebar_state=...)``."""
        return SIDEBAR_STATES[self.sidebar]

    @property
    def font_px(self) -> int:
        return FONT_SIZES[self.font_size]

    @property
    def date_pattern(self) -> str:
        """``strftime`` pattern for the chosen date format."""
        return DATE_FORMATS[self.date_format][0]

    @property
    def widget_date_format(self) -> str:
        """Pattern for ``st.date_input`` and ``DateColumn``."""
        return DATE_FORMATS[self.date_format][1]

    def format_date(self, value: date) -> str:
        return value.strftime(self.date_pattern)

    def format_number(self, value: float, decimals: int = 2) -> str:
        return group_digits(value, decimals, indian=self.number_format == "Indian")


_CHOICES: dict[str, tuple] = {
    "accent": tuple(ACCENTS),
    "font_size": tuple(FONT_SIZES),
    "dashboard_layout": DASHBOARD_LAYOUTS,
    "date_format": tuple(DATE_FORMATS),
    "number_format": NUMBER_FORMATS,
    "sidebar": tuple(SIDEBAR_STATES),
}
DEFAULTS = Preferences()


def group_digits(value: float, decimals: int = 2, indian: bool = True) -> str:
    """Format with thousands separators; Indian style groups by 2 after the first 3."""
    text = f"{abs(value):,.{decimals}f}"
    sign = "-" if value < 0 and float(text.replace(",", "")) != 0 else ""
    if not indian:
        return sign + text
    whole, _, frac = text.replace(",", "").partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join([*groups, tail])
    return sign + whole + (f".{frac}" if frac else "")


def settings_path() -> Path:
    """``settings.json`` beside the database (follows ``EXPENSE_DB_PATH``)."""
    return get_db_path().parent / SETTINGS_FILENAME


def _validated(raw: object) -> Preferences:
    """Keep only known keys with valid values; everything else uses the default."""
    if not isinstance(raw, dict):
        return DEFAULTS
    values = {}
    for f in fields(Preferences):
        if f.name not in raw:
            continue
        value = raw[f.name]
        default = getattr(DEFAULTS, f.name)
        if isinstance(default, bool):
            ok = isinstance(value, bool)
        else:
            ok = value in _CHOICES.get(f.name, ())
        if ok:
            values[f.name] = value
    return Preferences(**values)


_cache: dict[str, tuple[int, Preferences]] = {}


def load(path: Path | None = None) -> Preferences:
    """Read preferences; cached until the file changes. Never raises."""
    path = path or settings_path()
    try:
        mtime = path.stat().st_mtime_ns
    except OSError:
        return DEFAULTS
    cached = _cache.get(str(path))
    if cached and cached[0] == mtime:
        return cached[1]
    try:
        prefs = _validated(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        log.warning("Ignoring unreadable preferences file %s: %s", path, exc)
        prefs = DEFAULTS
    _cache[str(path)] = (mtime, prefs)
    return prefs


def save(prefs: Preferences, path: Path | None = None) -> None:
    """Write preferences atomically (temp file + rename), never touching the DB."""
    path = path or settings_path()
    prefs = _validated(asdict(prefs))  # never persist invalid values
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(asdict(prefs), indent=2), encoding="utf-8")
    os.replace(tmp, path)
    _cache.pop(str(path), None)
