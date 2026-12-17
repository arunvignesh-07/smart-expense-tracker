"""Smart Expense Tracker — Streamlit entry point.

Run with:  streamlit run app.py

This file only sets up the page and navigation. Each page lives in
``ui/views/``; business logic lives in ``expense.py`` / ``analytics.py``;
SQL lives in ``database.py``.
"""

from __future__ import annotations

import streamlit as st

from config import APP_NAME, BASE_DIR
from database import DatabaseError
from ui.components import get_manager
from ui.navigation import build_pages
from ui.styles import inject_styles


def main() -> None:
    st.set_page_config(
        page_title=APP_NAME,
        page_icon=":material/account_balance_wallet:",
        layout="wide",
        initial_sidebar_state="auto",  # expanded on desktop, collapsed on mobile
    )
    inject_styles()

    try:
        get_manager()  # make sure the database is reachable before rendering
    except DatabaseError as exc:
        st.error(f"Could not open the database: {exc}")
        st.stop()

    pages = build_pages()
    navigation = st.navigation(
        {
            "Overview": [pages["dashboard"], pages["add"], pages["transactions"]],
            "Insights": [pages["analytics"], pages["reports"]],
            "Manage": [pages["settings"]],
        }
    )

    with st.sidebar:
        st.caption("💡 Tip: the ⋮ menu → Settings switches light / dark theme.")

    st.logo(str(BASE_DIR / "assets" / "logo.svg"), size="large")
    navigation.run()


if __name__ == "__main__":
    main()
