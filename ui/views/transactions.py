"""Transactions: search, filter, sort, edit, delete and export."""

from __future__ import annotations

from datetime import date

import streamlit as st

import analytics
import storage
from database import DatabaseError
from expense import ValidationError
from ui.components import (
    TABLE_COLUMNS,
    empty_state,
    expense_form_fields,
    expense_table_config,
    filter_panel,
    flash,
    fmt_date,
    get_manager,
    money,
    page_header,
    show_flash,
)


@st.dialog("Edit expense")
def edit_dialog(expense_id: int) -> None:
    manager = get_manager()
    current = manager.get_expense(expense_id)
    if current is None:
        st.warning("This expense no longer exists.")
        return
    defaults = {**current, "expense_date": date.fromisoformat(current["expense_date"])}
    with st.form(f"edit_{expense_id}", border=False):
        values = expense_form_fields(
            manager.get_category_names(), defaults, key=f"edit{expense_id}"
        )
        saved = st.form_submit_button("Save changes", type="primary", width="stretch")
    if saved:
        try:
            manager.update_expense(expense_id, **values)
        except ValidationError as exc:
            st.error(str(exc))
        except DatabaseError as exc:  # e.g. storage full; the form keeps its values
            st.error(storage.save_failure_message(exc))
        else:
            flash("Expense updated")
            st.rerun()


@st.dialog("Delete expense?")
def delete_dialog(expense_id: int) -> None:
    manager = get_manager()
    current = manager.get_expense(expense_id)
    if current is None:
        st.warning("This expense no longer exists.")
        return
    st.write(
        f"**{current['description']}** — {money(current['amount'], 2)} "
        f"on {fmt_date(date.fromisoformat(current['expense_date']))}"
    )
    st.caption("This cannot be undone.")
    c1, c2 = st.columns(2)
    if c1.button("Cancel", width="stretch"):
        st.rerun()
    if c2.button("Delete", type="primary", icon=":material/delete:", width="stretch"):
        manager.delete_expense(expense_id)
        flash("Expense deleted", icon="🗑️")
        st.rerun()


def render() -> None:
    show_flash()
    manager = get_manager()
    page_header("Transactions", "Search, filter, edit and export your expenses")

    if manager.count() == 0:
        empty_state("No transactions yet", "Expenses you add will show up here.")
        return

    filters = filter_panel(manager.get_category_names())
    try:
        df = manager.list_expenses(filters)
    except ValidationError as exc:
        st.error(str(exc))
        return

    info, download = st.columns([3, 1], vertical_alignment="center")
    info.markdown(f"**{len(df):,}** transactions · **{money(df['amount'].sum(), 2)}** total")
    download.download_button(
        "Export CSV",
        data=analytics.to_csv_bytes(df[["id", *TABLE_COLUMNS]]),
        file_name=f"expenses_{date.today():%Y%m%d}.csv",
        mime="text/csv",
        icon=":material/download:",
        width="stretch",
        disabled=df.empty,
    )

    if df.empty:
        st.info("No transactions match these filters.", icon=":material/filter_alt_off:")
        return

    st.caption("Tap a row's checkbox to edit or delete it.")
    event = st.dataframe(
        df[["id", *TABLE_COLUMNS]],
        column_config=expense_table_config(),
        column_order=TABLE_COLUMNS,  # the ID stays in the data but isn't shown
        hide_index=True,
        width="stretch",
        height=min(36 * len(df) + 38, 520),
        on_select="rerun",
        selection_mode="single-row",
        key="txn_table",
    )

    selected_rows = event.selection.rows
    if selected_rows:
        row = df.iloc[selected_rows[0]]
        with st.container(border=True):
            st.markdown(
                f"**Selected:** {row['description']} · {money(row['amount'], 2)} · "
                f"{fmt_date(row['expense_date'])}"
            )
            c1, c2 = st.columns(2)
            if c1.button("Edit", icon=":material/edit:", width="stretch"):
                edit_dialog(int(row["id"]))
            if c2.button("Delete", icon=":material/delete:", width="stretch"):
                delete_dialog(int(row["id"]))
