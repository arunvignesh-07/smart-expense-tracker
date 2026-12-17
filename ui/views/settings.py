"""Settings: categories, data management and appearance."""

from __future__ import annotations

from html import escape

import streamlit as st

from config import get_db_path
from expense import ValidationError
from sample_data import generate_sample_expenses
from ui.components import flash, get_manager, page_header, section, show_flash


def render() -> None:
    show_flash()
    manager = get_manager()
    page_header("Settings", "Categories, data and appearance")

    left, right = st.columns(2, gap="large")
    with left:
        _categories_card(manager)
    with right:
        _data_card(manager)
        _appearance_card()


def _categories_card(manager) -> None:
    with st.container(border=True):
        section("Categories", "Default categories can't be removed")
        categories = manager.get_categories()
        chips = "".join(
            f'<span class="set-chip" style="margin-bottom:.4rem;'
            f'{"" if c["is_default"] else "background:rgba(240,112,48,.16)"}">'
            f"{escape(c['name'])}</span>"
            for c in categories
        )
        st.html(f"<div>{chips}</div>")

        with st.form("add_category", clear_on_submit=True, border=False):
            name = st.text_input("New category", max_chars=30, placeholder="e.g. Travel")
            if st.form_submit_button("Add category", icon=":material/add:", width="stretch"):
                try:
                    added = manager.add_category(name)
                except ValidationError as exc:
                    st.error(str(exc))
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


def _data_card(manager) -> None:
    with st.container(border=True):
        count = manager.count()
        section("Your data", f"{count:,} expenses stored locally in SQLite")
        st.caption(f"Database file: `{get_db_path()}`")

        if st.button(
            "Load sample data",
            icon=":material/dataset:",
            width="stretch",
            help="Adds ~6 months of fake expenses so you can explore the app.",
        ):
            rows = generate_sample_expenses()
            added = manager.db.add_expenses_bulk(rows)
            flash(f"Added {added} sample expenses")
            st.rerun()

        with st.expander("Danger zone", icon=":material/warning:"):
            st.write("Permanently delete **all** expenses. Categories are kept.")
            confirm = st.text_input("Type DELETE to confirm", key="confirm_delete_all")
            if st.button(
                "Delete all expenses",
                type="primary",
                width="stretch",
                disabled=confirm.strip() != "DELETE" or count == 0,
            ):
                removed = manager.delete_all_expenses()
                st.session_state.pop("confirm_delete_all", None)
                flash(f"Deleted {removed} expenses", icon="🗑️")
                st.rerun()


def _appearance_card() -> None:
    with st.container(border=True):
        section("Appearance")
        st.write(
            "Light and dark themes are built in. Open the **⋮ menu** (top-right) → "
            "**Settings** → **Choose app theme**. *Use system setting* follows your device."
        )
