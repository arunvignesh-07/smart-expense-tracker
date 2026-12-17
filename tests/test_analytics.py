"""Tests for analytics calculations (analytics.py)."""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

import analytics
from tests.conftest import make_df

ROWS = [
    ("2026-01-01", 100.0, "Food"),
    ("2026-01-10", 300.0, "Bills"),
    ("2026-02-03", 50.0, "Food"),
    ("2026-02-03", 25.0, "Shopping"),
    ("2026-03-05", 200.0, "Food"),
]


@pytest.fixture
def df() -> pd.DataFrame:
    return make_df(ROWS)


@pytest.fixture
def empty_df() -> pd.DataFrame:
    return make_df([])


def test_summary_metrics(df) -> None:
    metrics = analytics.summary_metrics(df, today=date(2026, 3, 20))
    assert metrics.total == 675.0
    assert metrics.count == 5
    assert metrics.current_month_total == 200.0
    assert metrics.previous_month_total == 75.0
    assert metrics.top_category == "Food"
    assert metrics.top_category_total == 350.0
    assert metrics.month_change_pct == pytest.approx((200 - 75) / 75 * 100)


def test_summary_metrics_empty(empty_df) -> None:
    metrics = analytics.summary_metrics(empty_df)
    assert metrics.total == 0 and metrics.top_category is None
    assert metrics.month_change_pct is None


def test_average_daily_includes_zero_days(df) -> None:
    # Jan 1 .. Mar 5 = 64 days inclusive
    assert analytics.average_daily_spending(df) == pytest.approx(675 / 64)


def test_category_breakdown(df) -> None:
    result = analytics.category_breakdown(df)
    assert result["category"].tolist() == ["Food", "Bills", "Shopping"]
    assert result["total"].tolist() == [350.0, 300.0, 25.0]
    assert result["share_pct"].sum() == pytest.approx(100.0)
    assert result.loc[0, "count"] == 3


def test_monthly_trend_fills_gaps() -> None:
    df = make_df([("2026-01-05", 10.0, "Food"), ("2026-03-05", 30.0, "Food")])
    trend = analytics.monthly_trend(df)
    assert trend["total"].tolist() == [10.0, 0.0, 30.0]
    assert trend["month"].dt.month.tolist() == [1, 2, 3]


def test_daily_spending_zero_fills(df) -> None:
    daily = analytics.daily_spending(df, date(2026, 2, 1), date(2026, 2, 5))
    assert daily["total"].tolist() == [0.0, 0.0, 75.0, 0.0, 0.0]


def test_weekday_average_has_seven_days(df) -> None:
    result = analytics.weekday_average(df)
    assert result["weekday"].tolist() == analytics.WEEKDAY_ORDER
    assert result["average"].sum() > 0


def test_extremes(df) -> None:
    highest, lowest = analytics.extremes(df, n=2)
    assert highest["amount"].tolist() == [300.0, 200.0]
    assert lowest["amount"].tolist() == [25.0, 50.0]


def test_compare_months(df) -> None:
    table = analytics.compare_months(df, pd.Period("2026-01"), pd.Period("2026-02"))
    food = table.set_index("category").loc["Food"]
    assert food["2026-01"] == 100.0 and food["2026-02"] == 50.0
    assert food["difference"] == -50.0


def test_available_months_newest_first(df) -> None:
    assert [str(m) for m in analytics.available_months(df)] == ["2026-03", "2026-02", "2026-01"]


def test_monthly_report(df) -> None:
    report = analytics.monthly_report(df, 2026, 2)
    assert report["label"] == "February 2026"
    assert report["total"] == 75.0
    assert report["count"] == 2
    assert report["previous_total"] == 400.0
    assert report["change_pct"] == pytest.approx(-81.25)
    assert report["average_daily"] == pytest.approx(75 / 28)
    assert report["top_category"] == "Food"


def test_empty_inputs_do_not_crash(empty_df) -> None:
    assert analytics.category_breakdown(empty_df).empty
    assert analytics.monthly_trend(empty_df).empty
    assert analytics.daily_spending(empty_df).empty
    assert analytics.available_months(empty_df) == []
    assert analytics.monthly_report(empty_df, 2026, 1)["total"] == 0


def test_csv_export(df) -> None:
    data = analytics.to_csv_bytes(df).decode("utf-8-sig")
    header = data.splitlines()[0]
    assert header.startswith("ID,Date,Description,Category,Amount")
    assert "2026-01-01" in data
    assert len(data.strip().splitlines()) == len(df) + 1
