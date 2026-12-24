"""Dashboard: headline numbers, trends and recent activity."""

from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

import analytics
import preferences
import storage_alerts
from ui import charts
from ui.components import (
    Kpi,
    change_html,
    empty_state,
    get_manager,
    kpi_grid,
    money,
    page_header,
    plot,
    section,
    transaction_list,
)
from ui.navigation import page


def _storage_banner() -> None:
    """Dismissible storage warning (spec §4.2). Hidden until the level rises again."""
    status = storage_alerts.check()
    if not status.show_banner:
        return
    critical = status.level == "critical"
    with st.container(border=True):
        (st.error if critical else st.warning)(
            storage_alerts.message(status),
            icon=":material/error:" if critical else ":material/warning:",
        )
        c1, c2 = st.columns(2)
        c1.page_link(page("settings"), label="Manage storage", icon=":material/storage:")
        if c2.button("Dismiss", key="storage_banner_dismiss", width="stretch"):
            storage_alerts.dismiss(status.level)
            st.rerun()


def render() -> None:
    manager = get_manager()
    df = manager.list_expenses()
    today = date.today()

    page_header("Dashboard", f"Your spending at a glance · {today:%A, %d %B %Y}")
    _storage_banner()

    if df.empty:
        empty_state(
            "No expenses yet",
            "Add your first expense, or load sample data from Settings to explore the app.",
        )
        c1, c2 = st.columns(2)
        c1.page_link(page("add"), label="Add your first expense", icon=":material/add_circle:")
        c2.page_link(page("settings"), label="Load sample data", icon=":material/dataset:")
        return

    metrics = analytics.summary_metrics(df, today)
    kpi_grid(
        [
            Kpi("Total spent", money(metrics.total), f"{metrics.count:,} transactions"),
            Kpi(
                f"This month · {today:%b}",
                money(metrics.current_month_total),
                change_html(metrics.month_change_pct),
            ),
            Kpi("Avg. daily spend", money(metrics.average_daily, 2), "Across all recorded days"),
            Kpi(
                "Top category",
                metrics.top_category or "—",
                money(metrics.top_category_total) + " total",
            ),
        ]
    )

    left, right = st.columns([3, 2], gap="large")
    with left:
        with st.container(border=True):
            section("Monthly spending", "Last 12 months · current month highlighted")
            trend = analytics.monthly_trend(df).tail(12)
            plot(charts.monthly_bars(trend), key="dash_monthly")
    with right:
        with st.container(border=True):
            section("By category", "All time")
            plot(
                charts.horizontal_bars(analytics.category_breakdown(df), "category"),
                key="dash_categories",
            )

    # Compact layout (Settings → Customization) keeps the core KPIs and charts only.
    if preferences.load().dashboard_layout == "Compact":
        st.page_link(
            page("transactions"), label="View all transactions", icon=":material/arrow_forward:"
        )
        return

    left, right = st.columns([3, 2], gap="large")
    with left:
        with st.container(border=True):
            section("Daily spending", "Last 30 days")
            daily = analytics.daily_spending(df, today - timedelta(days=29), today)
            plot(charts.daily_trend(daily), key="dash_daily")
    with right:
        with st.container(border=True):
            section("Recent transactions")
            transaction_list(df.head(6))
            st.page_link(
                page("transactions"), label="View all transactions", icon=":material/arrow_forward:"
            )
