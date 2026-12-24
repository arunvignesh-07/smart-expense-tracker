"""Add-expense form."""

from __future__ import annotations

import streamlit as st

import storage
from database import DatabaseError
from expense import ValidationError
from ui.components import (
    expense_form_fields,
    flash,
    get_manager,
    money,
    page_header,
    section,
    show_flash,
    transaction_list,
)


def render() -> None:
    show_flash()
    manager = get_manager()
    page_header("Add expense", "Record a new transaction")

    # Changing the form key after a successful save gives a fresh, empty
    # form. (``clear_on_submit`` would also wipe the inputs when validation
    # fails, which is annoying for the user.)
    form_version = st.session_state.setdefault("add_form_version", 0)

    left, right = st.columns([3, 2], gap="large")
    with left:
        with st.form(f"add_expense_{form_version}", border=True):
            values = expense_form_fields(manager.get_category_names(), key=f"add{form_version}")
            submitted = st.form_submit_button(
                "Save expense", type="primary", icon=":material/check:", width="stretch"
            )
        if submitted:
            try:
                manager.add_expense(**values)
            except ValidationError as exc:
                st.error(str(exc), icon=":material/error:")
            except DatabaseError as exc:  # e.g. storage full; the form keeps its values
                st.error(storage.save_failure_message(exc), icon=":material/error:")
            else:
                st.session_state["add_form_version"] = form_version + 1
                flash(
                    f"Saved {money(float(values['amount']), 2)} · {values['description'].strip()}"
                )
                st.rerun()

    with right:
        with st.container(border=True):
            section("Recently added")
            recent = manager.list_expenses()
            if recent.empty:
                st.caption("Nothing yet — your saved expenses will appear here.")
            else:
                transaction_list(recent.sort_values("id", ascending=False).head(5))
