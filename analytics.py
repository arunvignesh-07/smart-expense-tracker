"""Spending analytics built on pandas.

Every function here is *pure*: it receives a DataFrame (in the shape
produced by ``expense.rows_to_dataframe``) and returns numbers or new
DataFrames. Nothing touches the database or the UI, which makes these
functions quick to test with small hand-made DataFrames.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd

WEEKDAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


@dataclass(frozen=True)
class SummaryMetrics:
    total: float
    count: int
    current_month_total: float
    previous_month_total: float
    average_daily: float
    top_category: str | None
    top_category_total: float

    @property
    def month_change_pct(self) -> float | None:
        """Percent change of this month vs last month (None if no baseline)."""
        if self.previous_month_total == 0:
            return None
        return (
            (self.current_month_total - self.previous_month_total)
            / self.previous_month_total
            * 100
        )


def _month_start(day: date) -> pd.Timestamp:
    return pd.Timestamp(day.year, day.month, 1)


def filter_month(df: pd.DataFrame, year: int, month: int) -> pd.DataFrame:
    """Rows whose expense_date falls in the given month."""
    dates = df["expense_date"]
    return df[(dates.dt.year == year) & (dates.dt.month == month)]


def average_daily_spending(df: pd.DataFrame) -> float:
    """Total spend divided by calendar days from first to last expense.

    Days without any spending count too, so the figure answers
    "how much do I spend per day on average?".
    """
    if df.empty:
        return 0.0
    days = (df["expense_date"].max() - df["expense_date"].min()).days + 1
    return float(df["amount"].sum()) / days


def summary_metrics(df: pd.DataFrame, today: date | None = None) -> SummaryMetrics:
    """Headline numbers for the dashboard."""
    today = today or date.today()
    this_month = filter_month(df, today.year, today.month)
    prev = _month_start(today) - pd.DateOffset(months=1)
    last_month = filter_month(df, prev.year, prev.month)

    top_name, top_total = None, 0.0
    if not df.empty:
        totals = df.groupby("category")["amount"].sum()
        top_name = str(totals.idxmax())
        top_total = float(totals.max())

    return SummaryMetrics(
        total=float(df["amount"].sum()),
        count=len(df),
        current_month_total=float(this_month["amount"].sum()),
        previous_month_total=float(last_month["amount"].sum()),
        average_daily=average_daily_spending(df),
        top_category=top_name,
        top_category_total=top_total,
    )


def category_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Total, count, average and share per category, largest first."""
    columns = ["category", "total", "count", "average", "share_pct"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    grouped = (
        df.groupby("category", observed=True)["amount"]
        .agg(total="sum", count="count", average="mean")
        .reset_index()
    )
    grouped["share_pct"] = grouped["total"] / grouped["total"].sum() * 100
    grouped["category"] = grouped["category"].astype(str)
    return grouped.sort_values("total", ascending=False, ignore_index=True)[columns]


def payment_method_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Total and count per payment method, largest first."""
    if df.empty:
        return pd.DataFrame(columns=["payment_method", "total", "count"])
    grouped = (
        df.groupby("payment_method")["amount"]
        .agg(total="sum", count="count")
        .reset_index()
    )
    grouped["payment_method"] = grouped["payment_method"].astype(str)
    return grouped.sort_values("total", ascending=False, ignore_index=True)


def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Spending per calendar month, including months with zero spend."""
    columns = ["month", "total", "count"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    monthly = (
        df.set_index("expense_date")["amount"]
        .resample("MS")  # "Month Start" buckets
        .agg(["sum", "count"])
        .rename(columns={"sum": "total"})
        .reset_index()
        .rename(columns={"expense_date": "month"})
    )
    return monthly[columns]


def daily_spending(
    df: pd.DataFrame, start: date | None = None, end: date | None = None
) -> pd.DataFrame:
    """Spending per day between ``start`` and ``end`` (zero-filled)."""
    if df.empty and (start is None or end is None):
        return pd.DataFrame(columns=["date", "total"])
    start_ts = pd.Timestamp(start) if start else df["expense_date"].min()
    end_ts = pd.Timestamp(end) if end else df["expense_date"].max()
    all_days = pd.date_range(start_ts, end_ts, freq="D")
    daily = (
        df.groupby(df["expense_date"].dt.normalize())["amount"]
        .sum()
        .reindex(all_days, fill_value=0.0)
    )
    result = daily.rename_axis("date").reset_index(name="total")
    result["total"] = result["total"].astype("float64")
    return result


def weekday_average(df: pd.DataFrame) -> pd.DataFrame:
    """Average total spend per weekday (Mon..Sun), counting zero days."""
    daily = daily_spending(df)
    if daily.empty:
        return pd.DataFrame({"weekday": WEEKDAY_ORDER, "average": [0.0] * 7})
    daily["weekday"] = daily["date"].dt.day_name()
    averages = daily.groupby("weekday")["total"].mean().reindex(WEEKDAY_ORDER, fill_value=0.0)
    return averages.rename_axis("weekday").reset_index(name="average")


def extremes(df: pd.DataFrame, n: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The ``n`` highest and ``n`` lowest individual expenses."""
    highest = df.nlargest(n, "amount")
    lowest = df.nsmallest(n, "amount")
    return highest, lowest


def available_months(df: pd.DataFrame) -> list[pd.Period]:
    """Months that contain expenses, newest first."""
    if df.empty:
        return []
    periods = df["expense_date"].dt.to_period("M").unique()
    return sorted(periods, reverse=True)


def compare_months(df: pd.DataFrame, month_a: pd.Period, month_b: pd.Period) -> pd.DataFrame:
    """Per-category totals for two months plus the difference (b - a)."""
    def totals(period: pd.Period) -> pd.Series:
        subset = filter_month(df, period.year, period.month)
        return subset.groupby("category")["amount"].sum()

    label_a, label_b = str(month_a), str(month_b)
    table = pd.concat(
        [totals(month_a).rename(label_a), totals(month_b).rename(label_b)], axis=1
    ).fillna(0.0)
    table.index = table.index.astype(str)
    table = table.rename_axis("category").reset_index()
    if label_a == label_b:  # comparing a month to itself
        table = table.loc[:, ~table.columns.duplicated()]
        table["difference"] = 0.0
        return table
    table["difference"] = table[label_b] - table[label_a]
    return table.sort_values(label_b, ascending=False, ignore_index=True)


def monthly_report(df: pd.DataFrame, year: int, month: int) -> dict:
    """Everything needed for a one-month summary report."""
    month_df = filter_month(df, year, month)
    prev = pd.Timestamp(year, month, 1) - pd.DateOffset(months=1)
    prev_total = float(filter_month(df, prev.year, prev.month)["amount"].sum())
    total = float(month_df["amount"].sum())
    days_in_month = pd.Timestamp(year, month, 1).days_in_month
    breakdown = category_breakdown(month_df)

    return {
        "year": year,
        "month": month,
        "label": pd.Timestamp(year, month, 1).strftime("%B %Y"),
        "total": total,
        "count": len(month_df),
        "average_transaction": float(month_df["amount"].mean()) if len(month_df) else 0.0,
        "average_daily": total / days_in_month,
        "previous_total": prev_total,
        "change_pct": ((total - prev_total) / prev_total * 100) if prev_total else None,
        "top_category": breakdown.iloc[0]["category"] if not breakdown.empty else None,
        "categories": breakdown,
        "payment_methods": payment_method_breakdown(month_df),
        "largest": month_df.nlargest(5, "amount"),
        "transactions": month_df.sort_values("expense_date"),
    }


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Export expenses as UTF-8 CSV (with BOM so Excel shows ₹ correctly)."""
    export = df.copy()
    if "expense_date" in export:
        export["expense_date"] = export["expense_date"].dt.strftime("%Y-%m-%d")
    rename = {
        "id": "ID",
        "expense_date": "Date",
        "description": "Description",
        "category": "Category",
        "amount": "Amount",
        "payment_method": "Payment Method",
        "notes": "Notes",
        "created_at": "Created At",
        "updated_at": "Updated At",
    }
    export = export.rename(columns=rename)
    return export.to_csv(index=False).encode("utf-8-sig")
