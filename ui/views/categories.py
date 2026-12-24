"""Categories: manage categories and see how each one is used."""

from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

import analytics
import storage
from database import DatabaseError
from expense import ValidationError
from ui.components import flash, get_manager, money, page_header, section, show_flash


def render() -> None:
    show_flash()
    manager = get_manager()
    page_header("Categories", "Organise your spending")
    left, right = st.columns([2, 3], gap="large")
    with left:
        categories_card(manager)
    with right:
        usage_card(manager)


def usage_card(manager) -> None:
    """Expenses and total per category, including categories not used yet."""
    with st.container(border=True):
        section("How each category is used", "All time")
        breakdown = analytics.category_breakdown(manager.list_expenses())
        names = manager.get_category_names()
        usage = (
            pd.DataFrame({"category": names})
            .merge(breakdown[["category", "count", "total"]], on="category", how="left")
            .fillna({"count": 0, "total": 0.0})
            .astype({"count": int})
            .sort_values(["total", "category"], ascending=[False, True], ignore_index=True)
        )
        rows = "".join(
            '<div class="set-txn"><div class="left">'
            f'<div class="desc">{escape(r.category)}</div>'
            f'<div class="meta">{r.count:,} expense{"s" if r.count != 1 else ""}</div>'
            f'</div><div class="amt">{money(r.total, 2)}</div></div>'
            for r in usage.itertuples()
        )
        st.html(f'<div class="set-txn-list">{rows}</div>')


def categories_card(manager) -> None:
    """Add / remove categories (shared by this page and Settings → Categories)."""
    with st.container(border=True):
        section("Manage categories", "Default categories can't be removed")
        categories = manager.get_categories()
        chips = "".join(
            f'<span class="set-chip" style="margin-bottom:.4rem;'
            f'{"" if c["is_default"] else "background:rgba(240,112,48,.16)"}">'
            f"{escape(c['name'])}</span>"
            for c in categories
        )
        st.html(f"<div>{chips}</div>")

        with st.form("add_category", clear_on_submit=True, border=False):
            name = st.text_input(
                "New category", max_chars=30, placeholder="e.g. Travel", key="new_category"
            )
            if st.form_submit_button("Add category", icon=":material/add:", width="stretch"):
                try:
                    added = manager.add_category(name)
                except ValidationError as exc:
                    st.error(str(exc))
                except DatabaseError as exc:
                    st.error(storage.save_failure_message(exc))
                else:
                    flash(f"Category '{added}' added")
                    st.rerun()

        custom = [c["name"] for c in categories if not c["is_default"]]
        if custom:
            to_delete = st.selectbox("Remove a custom category", custom, key="cat_delete")
            if st.button("Remove category", icon=":material/delete:", width="stretch"):
                try:
                    manager.delete_category(to_delete)
                except ValidationError as exc:
                    st.error(str(exc))
                else:
                    flash(f"Category '{to_delete}' removed", icon="🗑️")
                    st.rerun()
