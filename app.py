"""Smart Expense Tracker — Streamlit entry point.

Run with:  streamlit run app.py

This file only sets up the page and navigation. Each page lives in
``ui/views/``; business logic lives in ``expense.py`` / ``analytics.py``;
SQL lives in ``database.py``.
"""

from __future__ import annotations

import streamlit as st

import preferences
import storage_alerts
from config import APP_NAME, BASE_DIR
from database import DatabaseError
from ui.components import get_manager
from ui.navigation import build_pages
from ui.styles import inject_styles

ASSETS = BASE_DIR / "assets"


def logo_path() -> str:
    """Concept 2 logo; the dark theme gets the lighter wordmark (spec §5)."""
    dark = getattr(st.context.theme, "type", None) == "dark"
    return str(ASSETS / ("logo-dark.svg" if dark else "logo.svg"))


def main() -> None:
    st.set_page_config(
        page_title=APP_NAME,
        page_icon=str(ASSETS / "logo-mark.svg"),
        layout="wide",
        # Settings → Customization → Sidebar; "auto" = expanded on desktop, collapsed on phones.
        initial_sidebar_state=preferences.load().sidebar_state,
    )
    inject_styles()

    try:
        get_manager()  # make sure the database is reachable before rendering
    except DatabaseError as exc:
        st.error(f"Could not open the database: {exc}")
        st.stop()

    _storage_alert()

    pages = build_pages()
    # Sidebar groups follow spec §2.1. Budgets, Recurring Expenses, Savings Goals and
    # Payment Methods are deferred until database migrations exist (see CLAUDE.md),
    # so they aren't listed: navigation items must lead somewhere real.
    navigation = st.navigation(
        {
            "": [
                pages["dashboard"],
                pages["transactions"],
                pages["analytics"],
                pages["reports"],
                pages["add"],  # visibility="hidden": reached via the header action
            ],
            "Financial management": [pages["categories"]],
            "Preferences": [pages["settings"]],
        }
    )
    _header_actions(navigation, pages)
    _bottom_nav(navigation, pages)

    with st.sidebar:
        st.caption("💡 Tip: the ⋮ menu (top right) switches between light and dark themes.")

    # One image for the sidebar and the collapsed/phone top bar: logo plus app name (spec §2.3).
    st.logo(logo_path(), size="large")
    navigation.run()


def _header_actions(current: st.Page, pages: dict[str, st.Page]) -> None:
    """Top-right actions shown on every page (spec §2.1): Add expense."""
    if current.url_path == pages["add"].url_path:
        return
    with st.container(key="header_actions", horizontal=True, horizontal_alignment="right"):
        if st.button("Add expense", type="primary", icon=":material/add:", key="header_add"):
            st.switch_page(pages["add"])


# Mobile bottom navigation (spec §2.2). Add expense stays in the top bar, not here.
BOTTOM_NAV = (
    ("dashboard", "Dashboard"),
    ("transactions", "Transactions"),
    ("analytics", "Analytics"),
    ("settings", "Settings"),
)


def _bottom_nav(current: st.Page, pages: dict[str, st.Page]) -> None:
    """Fixed bottom bar on phones; hidden by CSS on wider screens (ui/styles.py)."""
    with st.container(key="bottom_nav", horizontal=True, horizontal_alignment="distribute"):
        for name, label in BOTTOM_NAV:
            page = pages[name]
            active = page.url_path == current.url_path
            # The key marks the current page so CSS can highlight it.
            with st.container(key=f"bn_{'on' if active else 'off'}_{name}"):
                st.page_link(page, label=label, icon=page.icon)


def _storage_alert() -> None:
    """Toast when storage use rises to a new level (spec §4.3). Never blocks the app."""
    try:
        status = storage_alerts.check()
    except Exception:  # a monitoring failure must not stop the app
        return
    if status.new_alert:
        icon = "🚨" if status.level == "critical" else "⚠️"
        st.toast(storage_alerts.message(status), icon=icon, duration="long")


if __name__ == "__main__":
    main()
