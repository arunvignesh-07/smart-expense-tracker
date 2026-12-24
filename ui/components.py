"""Reusable UI building blocks shared by several pages."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from html import escape

import pandas as pd
import streamlit as st

import preferences
from config import CURRENCY_SYMBOL, PAYMENT_METHODS, get_db_path
from database import Database
from expense import ExpenseFilter, ExpenseManager
from ui.charts import PLOTLY_CONFIG


# ---------------------------------------------------------------------- #
# Shared state
# ---------------------------------------------------------------------- #
@st.cache_resource
def _create_manager(db_path: str) -> ExpenseManager:
    """Create one ExpenseManager per database file.

    ``@st.cache_resource`` keeps the object alive across reruns, so the
    database isn't re-initialised every time the user clicks something.
    """
    return ExpenseManager(Database(db_path))


def get_manager() -> ExpenseManager:
    return _create_manager(str(get_db_path()))


def flash(message: str, icon: str = "✅") -> None:
    """Queue a toast to show after the next ``st.rerun()``."""
    st.session_state["_flash"] = (message, icon)


def show_flash() -> None:
    if "_flash" in st.session_state:
        message, icon = st.session_state.pop("_flash")
        st.toast(message, icon=icon)


# ---------------------------------------------------------------------- #
# Formatting
# ---------------------------------------------------------------------- #
def money(value: float, decimals: int | None = None) -> str:
    """Format a number as currency, e.g. ₹1,23,456.50 (Indian) or ₹123,456.50.

    Digit grouping follows Settings → Customization → Number format.
    """
    if decimals is None:
        decimals = 0 if abs(value) >= 10_000 else 2
    formatted = preferences.load().format_number(value, decimals)
    if formatted.startswith("-"):
        return f"-{CURRENCY_SYMBOL}{formatted[1:]}"
    return f"{CURRENCY_SYMBOL}{formatted}"


def fmt_date(value: date) -> str:
    """A date in the user's chosen format (Settings → Customization)."""
    return preferences.load().format_date(value)


def date_widget_format() -> str:
    """Date pattern for ``st.date_input`` and ``DateColumn``."""
    return preferences.load().widget_date_format


def change_html(pct: float | None, suffix: str = "vs last month") -> str:
    """Arrow + percentage. For spending, *up* is shown as the warning colour."""
    if pct is None:
        return f"<span>No data {escape(suffix)}</span>"
    arrow, css = ("▲", "up") if pct > 0 else ("▼", "down") if pct < 0 else ("•", "")
    return f'<span class="{css}">{arrow} {abs(pct):.1f}%</span> {escape(suffix)}'


# ---------------------------------------------------------------------- #
# Display components
# ---------------------------------------------------------------------- #
def page_header(title: str, subtitle: str = "") -> None:
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    st.html(f'<div class="set-header"><h1>{escape(title)}</h1>{sub}</div>')


def section(title: str, caption: str = "") -> None:
    cap = f'<div class="set-caption">{escape(caption)}</div>' if caption else ""
    st.html(f'<div class="set-section">{escape(title)}</div>{cap}')


@dataclass
class Kpi:
    label: str
    value: str
    sub_html: str = ""  # already-escaped HTML


def kpi_grid(cards: list[Kpi]) -> None:
    """Render KPI cards in a CSS grid that wraps on narrow screens."""
    items = "".join(
        f'<div class="set-kpi"><div class="label">{escape(card.label)}</div>'
        f'<div class="value" title="{escape(card.value)}">{escape(card.value)}</div>'
        f'<div class="sub">{card.sub_html}</div></div>'
        for card in cards
    )
    cols = min(len(cards), 4)
    st.html(
        f'<div class="set-kpi-wrap"><div class="set-kpi-grid cols-{cols}" '
        f'style="--cols:{cols}">{items}</div></div>'
    )


def transaction_list(df: pd.DataFrame) -> None:
    """Compact list of transactions — reads well on any screen width."""
    rows = []
    for row in df.itertuples():
        rows.append(
            '<div class="set-txn"><div class="left">'
            f'<div class="desc">{escape(str(row.description))}</div>'
            f'<div class="meta"><span class="set-chip">{escape(str(row.category))}</span>'
            f"{fmt_date(row.expense_date)} · {escape(str(row.payment_method))}</div>"
            f'</div><div class="amt">{money(row.amount, 2)}</div></div>'
        )
    st.html(f'<div class="set-txn-list">{"".join(rows)}</div>')


def empty_state(title: str, message: str, icon: str = "🧾") -> None:
    st.html(
        f'<div class="set-empty"><div class="icon">{icon}</div>'
        f"<h3>{escape(title)}</h3><p>{escape(message)}</p></div>"
    )


def expense_table_config() -> dict:
    """Column formatting for ``st.dataframe`` views of expenses."""
    return {
        "id": st.column_config.NumberColumn("ID", width="small", format="%d"),
        "expense_date": st.column_config.DateColumn("Date", format=date_widget_format()),
        "description": st.column_config.TextColumn("Description"),
        "category": st.column_config.TextColumn("Category"),
        "amount": st.column_config.NumberColumn("Amount", format=f"{CURRENCY_SYMBOL}%.2f"),
        "payment_method": st.column_config.TextColumn("Payment"),
        "notes": st.column_config.TextColumn("Notes", width="medium"),
    }


# Description + amount come first so both are visible on narrow phone screens;
# the remaining columns scroll sideways inside the table.
TABLE_COLUMNS = ["description", "amount", "expense_date", "category", "payment_method", "notes"]


# ---------------------------------------------------------------------- #
# Inputs
# ---------------------------------------------------------------------- #
def expense_form_fields(
    categories: list[str], defaults: dict | None = None, key: str = "new"
) -> dict:
    """Input widgets shared by the Add and Edit forms.

    Must be called inside an ``st.form``. Returns the raw values; the
    ExpenseManager validates them.
    """
    defaults = defaults or {}
    left, right = st.columns(2)
    with left:
        amount = st.number_input(
            f"Amount ({CURRENCY_SYMBOL})",
            min_value=0.0,
            max_value=10_000_000.0,
            value=defaults.get("amount"),
            step=10.0,
            format="%.2f",
            placeholder="0.00",
            key=f"{key}_amount",
        )
        category_default = defaults.get("category")
        category = st.selectbox(
            "Category",
            categories,
            index=categories.index(category_default) if category_default in categories else 0,
            key=f"{key}_category",
        )
    with right:
        expense_date = st.date_input(
            "Date",
            value=defaults.get("expense_date", date.today()),
            max_value=date.today(),
            format=date_widget_format(),
            key=f"{key}_date",
        )
        method_default = defaults.get("payment_method")
        payment_method = st.selectbox(
            "Payment method",
            PAYMENT_METHODS,
            index=PAYMENT_METHODS.index(method_default) if method_default in PAYMENT_METHODS else 0,
            key=f"{key}_method",
        )
    description = st.text_input(
        "Description",
        value=defaults.get("description", ""),
        max_chars=120,
        placeholder="e.g. Groceries at the market",
        key=f"{key}_description",
    )
    notes = st.text_area(
        "Notes (optional)",
        value=defaults.get("notes", ""),
        max_chars=500,
        height=90,
        placeholder="Any extra details…",
        key=f"{key}_notes",
    )
    return {
        "amount": amount if amount is not None else "",
        "category": category,
        "expense_date": expense_date,
        "payment_method": payment_method,
        "description": description,
        "notes": notes,
    }


SORT_OPTIONS = {
    "Newest first": ("expense_date", True),
    "Oldest first": ("expense_date", False),
    "Highest amount": ("amount", True),
    "Lowest amount": ("amount", False),
}

DATE_PRESETS = ["All time", "This month", "Last 30 days", "Last 90 days", "This year", "Custom"]


def date_range_for_preset(
    preset: str, today: date | None = None
) -> tuple[date | None, date | None]:
    today = today or date.today()
    if preset == "This month":
        return today.replace(day=1), today
    if preset == "Last 30 days":
        return today - timedelta(days=29), today
    if preset == "Last 90 days":
        return today - timedelta(days=89), today
    if preset == "This year":
        return today.replace(month=1, day=1), today
    return None, None


def date_range_picker(key: str, default: str = "All time") -> tuple[date | None, date | None]:
    """A preset selector, plus a calendar range picker when 'Custom' is chosen."""
    preset = st.selectbox(
        "Period", DATE_PRESETS, index=DATE_PRESETS.index(default), key=f"{key}_preset"
    )
    if preset != "Custom":
        return date_range_for_preset(preset)
    picked = st.date_input(
        "Date range",
        value=(date.today() - timedelta(days=29), date.today()),
        max_value=date.today(),
        format=date_widget_format(),
        key=f"{key}_range",
    )
    if isinstance(picked, tuple) and len(picked) == 2:
        return picked[0], picked[1]
    st.caption("Select an end date to apply the range.")
    return (picked[0], None) if picked else (None, None)


def filter_panel(categories: list[str], key: str = "txn") -> ExpenseFilter:
    """Search box + sort on top; the other filters live in an expander."""
    top_left, top_right = st.columns([3, 2], vertical_alignment="bottom")
    with top_left:
        search = st.text_input(
            "Search",
            placeholder="Search description or notes…",
            key=f"{key}_search",
            label_visibility="collapsed",
        )
    with top_right:
        sort_label = st.selectbox(
            "Sort", list(SORT_OPTIONS), key=f"{key}_sort", label_visibility="collapsed"
        )

    with st.expander("Filters", icon=":material/tune:"):
        c1, c2, c3 = st.columns(3)
        with c1:
            chosen_categories = st.multiselect(
                "Category", categories, placeholder="All categories", key=f"{key}_cats"
            )
        with c2:
            chosen_methods = st.multiselect(
                "Payment method", PAYMENT_METHODS, placeholder="All methods", key=f"{key}_methods"
            )
        with c3:
            start, end = date_range_picker(key)

    sort_by, descending = SORT_OPTIONS[sort_label]
    return ExpenseFilter(
        search_text=search,
        categories=chosen_categories,
        payment_methods=chosen_methods,
        start_date=start,
        end_date=end,
        sort_by=sort_by,
        descending=descending,
    )


def plot(fig, key: str | None = None) -> None:
    """Render a Plotly figure responsively (resizes with its container)."""
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG, theme="streamlit", key=key)
