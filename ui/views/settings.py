"""Settings: categories, data management and appearance."""

from __future__ import annotations

from datetime import date
from html import escape

import streamlit as st

import analytics
from config import RUNTIME, get_db_path
from expense import ValidationError
from importer import import_expenses
from sample_data import generate_sample_expenses
from ui.components import flash, get_manager, page_header, section, show_flash

STORAGE_NOTES = {
    "server": "Database file: `{path}`",
    "web": (
        "Data lives in this browser only. It isn't uploaded anywhere and isn't "
        "shared between devices. Clearing this site's browser data erases it, so "
        "download a backup now and then."
    ),
    "desktop": (
        "Data is a file in this app's data folder on this computer "
        r"(Windows: %APPDATA%\Smart Expense Tracker\data, macOS: "
        "~/Library/Application Support/Smart Expense Tracker/data, Linux: "
        "~/.config/Smart Expense Tracker/data). It is never "
        "uploaded, and it is kept when you update or uninstall the app."
    ),
    "android": (
        "Data is stored inside this app on your phone and never uploaded. "
        "Uninstalling the app erases it, so download a backup first."
    ),
}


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
        section("Your data", f"{count:,} expenses saved privately on this device")
        st.caption(STORAGE_NOTES.get(RUNTIME, "").format(path=get_db_path()))

        st.download_button(
            "Download backup (CSV)",
            data=analytics.to_csv_bytes(manager.list_expenses()),
            file_name=f"expense_backup_{date.today():%Y%m%d}.csv",
            mime="text/csv",
            icon=":material/backup:",
            width="stretch",
            disabled=count == 0,
        )
        _import_section(manager)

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


def _import_section(manager) -> None:
    with st.expander("Import from CSV", icon=":material/upload_file:"):
        st.write(
            "Restore a backup or move data from another device. Use a CSV exported "
            "from this app, or any file with **Date, Description, Category, Amount** "
            "columns. Expenses already here are skipped."
        )
        uploaded = st.file_uploader("CSV file", type=["csv"], key="import_file")
        if uploaded is not None and st.button(
            "Import expenses", type="primary", icon=":material/upload:", width="stretch"
        ):
            try:
                result = import_expenses(manager, uploaded.getvalue())
            except ValidationError as exc:
                st.error(str(exc))
                return
            parts = [f"Imported {result.added} expense(s)"]
            if result.duplicates:
                parts.append(f"skipped {result.duplicates} already present")
            if result.new_categories:
                parts.append(f"added categories: {', '.join(result.new_categories)}")
            (st.success if result.added or result.duplicates else st.warning)(
                "; ".join(parts) + "."
            )
            if result.errors:
                st.warning(f"{result.failed} row(s) were skipped because of errors:")
                st.code("\n".join(result.errors[:20]), language=None)


def _appearance_card() -> None:
    with st.container(border=True):
        section("Appearance")
        st.write(
            "Light and dark themes are built in. Open the **⋮ menu** (top-right) → "
            "**Settings** → **Choose app theme**. *Use system setting* follows your device."
        )
