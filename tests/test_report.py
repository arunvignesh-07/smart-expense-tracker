"""Tests for the downloadable reports (report.py)."""

from __future__ import annotations

import analytics
import report
from tests.conftest import make_df


def _report() -> dict:
    df = make_df([("2026-02-01", 120.0, "Food"), ("2026-02-10", 80.0, "Bills")])
    df.loc[0, "description"] = "<script>alert('x')</script>"
    return analytics.monthly_report(df, 2026, 2)


def test_html_report_contains_totals_and_escapes_text() -> None:
    html = report.monthly_report_html(_report())
    assert "Expense report — February 2026" in html
    assert "200.00" in html
    assert "<script>alert" not in html  # user text is escaped
    assert "&lt;script&gt;" in html


def test_summary_csv() -> None:
    data = report.monthly_summary_csv(_report()).decode("utf-8-sig").splitlines()
    assert data[0] == "Category,Total,Transactions,Average,Share %"
    assert data[1].startswith("Food,120.0,1")


def test_report_filename() -> None:
    assert report.report_filename(_report(), "html") == "expense_report_2026-02.html"
