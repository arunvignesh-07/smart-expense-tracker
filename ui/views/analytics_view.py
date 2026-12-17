"""Analytics: category, trend, daily, extremes and month comparison."""

from __future__ import annotations

import streamlit as st

import analytics
from config import CURRENCY_SYMBOL
from expense import ExpenseFilter
from ui import charts
from ui.components import (
    TABLE_COLUMNS,
    Kpi,
    date_range_picker,
    empty_state,
    expense_table_config,
    get_manager,
    kpi_grid,
    money,
    page_header,
    plot,
    section,
)


def render() -> None:
    manager = get_manager()
    page_header("Analytics", "Understand where your money goes")

    all_df = manager.list_expenses()
    if all_df.empty:
        empty_state("Nothing to analyse yet", "Add a few expenses to unlock analytics.", "📊")
        return

    c1, c2 = st.columns([1, 2])
    with c1:
        start, end = date_range_picker("analytics", default="Last 90 days")
    with c2:
        chosen = st.multiselect(
            "Categories",
            manager.get_category_names(),
            placeholder="All categories",
            key="analytics_categories",
        )
    df = manager.list_expenses(ExpenseFilter(start_date=start, end_date=end, categories=chosen))
    if df.empty:
        st.info("No expenses in this period.", icon=":material/info:")
        return

    breakdown = analytics.category_breakdown(df)
    kpi_grid(
        [
            Kpi("Spent in period", money(df["amount"].sum()), f"{len(df):,} transactions"),
            Kpi("Avg. per transaction", money(df["amount"].mean(), 2)),
            Kpi("Avg. daily spend", money(analytics.average_daily_spending(df), 2)),
            Kpi(
                "Largest category",
                str(breakdown.iloc[0]["category"]),
                f"{breakdown.iloc[0]['share_pct']:.0f}% of spending",
            ),
        ]
    )

    tabs = st.tabs(["Categories", "Trends", "Daily", "Highest & lowest", "Compare months"])

    with tabs[0]:
        left, right = st.columns([3, 2], gap="large")
        with left:
            section("Spending by category")
            plot(charts.horizontal_bars(breakdown, "category"), key="an_cat")
        with right:
            section("Category details")
            st.dataframe(
                breakdown,
                hide_index=True,
                width="stretch",
                column_order=["category", "total", "count", "share_pct"],
                column_config={
                    "category": "Category",
                    "total": st.column_config.NumberColumn(
                        "Total", format=f"{CURRENCY_SYMBOL}%.0f"
                    ),
                    "count": st.column_config.NumberColumn("Txns", format="%d"),
                    "share_pct": st.column_config.ProgressColumn(
                        "Share", format="%.0f%%", min_value=0, max_value=100
                    ),
                },
            )
        section("By payment method")
        plot(
            charts.horizontal_bars(analytics.payment_method_breakdown(df), "payment_method"),
            key="an_pay",
        )

    with tabs[1]:
        section("Monthly spending trend", "Uses all data for the selected categories")
        trend_source = manager.list_expenses(ExpenseFilter(categories=chosen))
        plot(charts.monthly_bars(analytics.monthly_trend(trend_source)), key="an_trend")

    with tabs[2]:
        section("Daily spending", "Days with no spending count as zero")
        plot(charts.daily_trend(analytics.daily_spending(df, start, end)), key="an_daily")
        section("Average spend by weekday")
        plot(charts.weekday_bars(analytics.weekday_average(df)), key="an_weekday")

    with tabs[3]:
        highest, lowest = analytics.extremes(df, n=5)
        config = expense_table_config()
        section("Top 5 highest expenses")
        st.dataframe(highest[TABLE_COLUMNS], hide_index=True, width="stretch", column_config=config)
        section("Top 5 lowest expenses")
        st.dataframe(lowest[TABLE_COLUMNS], hide_index=True, width="stretch", column_config=config)

    with tabs[4]:
        _month_comparison(manager.list_expenses(ExpenseFilter(categories=chosen)))


def _month_comparison(df) -> None:
    months = analytics.available_months(df)
    if len(months) < 2:
        st.info("You need expenses in at least two different months to compare.")
        return
    labels = [m.strftime("%B %Y") for m in months]
    c1, c2 = st.columns(2)
    a = c1.selectbox("Compare", labels, index=1, key="cmp_a")
    b = c2.selectbox("with", labels, index=0, key="cmp_b")
    month_a, month_b = months[labels.index(a)], months[labels.index(b)]
    if month_a == month_b:
        st.warning("Pick two different months.")
        return

    table = analytics.compare_months(df, month_a, month_b)
    total_a, total_b = table[str(month_a)].sum(), table[str(month_b)].sum()
    change = (total_b - total_a) / total_a * 100 if total_a else None
    kpi_grid(
        [
            Kpi(a, money(total_a)),
            Kpi(b, money(total_b)),
            Kpi(
                "Difference",
                ("+" if total_b >= total_a else "−") + money(abs(total_b - total_a)),
                f"{change:+.1f}%" if change is not None else "",
            ),
        ]
    )
    plot(charts.month_comparison_bars(table, str(month_a), str(month_b)), key="an_cmp")
    st.dataframe(
        table.rename(
            columns={
                str(month_a): a,
                str(month_b): b,
                "difference": "Change",
                "category": "Category",
            }
        ),
        hide_index=True,
        width="stretch",
        column_config={
            col: st.column_config.NumberColumn(format="%.2f") for col in (a, b, "Change")
        },
    )
