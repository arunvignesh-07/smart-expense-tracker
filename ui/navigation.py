"""Page registry, so any page can link to any other page."""

from __future__ import annotations

import streamlit as st

_pages: dict[str, st.Page] = {}


def build_pages() -> dict[str, st.Page]:
    # Imported here to avoid circular imports (views import this module).
    from ui.views import add_expense, analytics_view, dashboard, reports, settings, transactions

    _pages.update(
        {
            "dashboard": st.Page(
                dashboard.render,
                title="Dashboard",
                icon=":material/space_dashboard:",
                url_path="dashboard",
                default=True,
            ),
            "add": st.Page(
                add_expense.render,
                title="Add Expense",
                icon=":material/add_circle:",
                url_path="add",
            ),
            "transactions": st.Page(
                transactions.render,
                title="Transactions",
                icon=":material/receipt_long:",
                url_path="transactions",
            ),
            "analytics": st.Page(
                analytics_view.render,
                title="Analytics",
                icon=":material/insights:",
                url_path="analytics",
            ),
            "reports": st.Page(
                reports.render, title="Reports", icon=":material/description:", url_path="reports"
            ),
            "settings": st.Page(
                settings.render, title="Settings", icon=":material/settings:", url_path="settings"
            ),
        }
    )
    return _pages


def page(name: str) -> st.Page:
    return _pages[name]
