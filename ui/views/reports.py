"""Reports: monthly summaries and downloads."""

from __future__ import annotations

from datetime import date

import streamlit as st

import analytics
import report as report_builder
from ui import charts
from ui.components import (
    TABLE_COLUMNS,
    Kpi,
    change_html,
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
    page_header("Reports", "Monthly summaries and downloadable exports")

    df = manager.list_expenses()
    if df.empty:
        empty_state("No reports yet", "Reports appear once you have recorded expenses.", "📄")
        return

    months = analytics.available_months(df)
    labels = [m.strftime("%B %Y") for m in months]
    choice = st.selectbox("Month", labels, key="report_month")
    period = months[labels.index(choice)]
    report = analytics.monthly_report(df, period.year, period.month)

    kpi_grid(
        [
            Kpi("Total spent", money(report["total"]), change_html(report["change_pct"])),
            Kpi(
                "Transactions",
                f"{report['count']:,}",
                f"Avg. {money(report['average_transaction'], 2)} each",
            ),
            Kpi("Avg. per day", money(report["average_daily"], 2), "Over the whole month"),
            Kpi("Top category", str(report["top_category"] or "—")),
        ]
    )

    with st.container(border=True):
        section("Downloads")
        c1, c2, c3 = st.columns(3)
        c1.download_button(
            "Full report (HTML)",
            data=report_builder.monthly_report_html(report),
            file_name=report_builder.report_filename(report, "html"),
            mime="text/html",
            icon=":material/description:",
            width="stretch",
            help="Open in a browser and print / save as PDF.",
        )
        c2.download_button(
            "Category summary (CSV)",
            data=report_builder.monthly_summary_csv(report),
            file_name=report_builder.report_filename(report, "csv").replace("report", "summary"),
            mime="text/csv",
            icon=":material/table_chart:",
            width="stretch",
        )
        c3.download_button(
            "This month's transactions (CSV)",
            data=analytics.to_csv_bytes(report["transactions"][["id", *TABLE_COLUMNS]]),
            file_name=report_builder.report_filename(report, "csv").replace(
                "report", "transactions"
            ),
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
        )
        st.download_button(
            "Export ALL transactions (CSV)",
            data=analytics.to_csv_bytes(df[["id", *TABLE_COLUMNS]]),
            file_name=f"all_expenses_{date.today():%Y%m%d}.csv",
            mime="text/csv",
            icon=":material/cloud_download:",
            type="tertiary",
        )

    left, right = st.columns([3, 2], gap="large")
    with left:
        section(f"Daily spending · {choice}")
        start = period.start_time.date()
        end = min(period.end_time.date(), date.today())
        plot(charts.daily_trend(analytics.daily_spending(df, start, end)), key="rep_daily")
    with right:
        section("By category")
        plot(charts.horizontal_bars(report["categories"], "category"), key="rep_cat")

    section("Largest expenses this month")
    st.dataframe(
        report["largest"][TABLE_COLUMNS],
        hide_index=True,
        width="stretch",
        column_config=expense_table_config(),
    )
