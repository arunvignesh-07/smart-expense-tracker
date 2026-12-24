"""Plotly figure builders.

Each function takes an analytics DataFrame and returns a ``go.Figure``.
Design rules applied throughout:
* one hue per chart unless a second series is truly needed;
* thin bars with rounded data-ends, recessive gridlines, a single y-axis;
* hover tooltips on every mark, values formatted with the currency.
Plotly figures resize with their container, which keeps them responsive.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

import preferences
from config import CURRENCY_SYMBOL

# The main series uses the user's accent colour (Settings → Customization).
# The second series is orange, or blue when the accent itself is orange.
SECONDARY = "#f07030"
SECONDARY_FOR_ORANGE = "#2f84e6"
GRID = "rgba(128,128,128,0.18)"
MUTED = "rgba(128,128,128,0.55)"

PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}

_money_hover = f"{CURRENCY_SYMBOL}%{{y:,.2f}}"


def _accent() -> str:
    return preferences.load().accent_hex


def _accent_alpha(alpha: float) -> str:
    """The accent colour as ``rgba(...)`` with the given opacity."""
    hex_ = _accent().lstrip("#")
    r, g, b = (int(hex_[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def _secondary() -> str:
    return SECONDARY_FOR_ORANGE if preferences.load().accent == "Orange" else SECONDARY


def _base_layout(fig: go.Figure, height: int, show_legend: bool = False) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=4, r=12, t=8 if not show_legend else 36, b=4),
        showlegend=show_legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        hoverlabel=dict(font_size=13),
        bargap=0.4,
        barcornerradius=4,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(size=12),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, title=None, fixedrange=True)
    fig.update_yaxes(
        gridcolor=GRID,
        zeroline=False,
        title=None,
        fixedrange=True,
        tickprefix=CURRENCY_SYMBOL,
        separatethousands=True,
    )
    return fig


def empty_figure(message: str = "No data for this selection", height: int = 260) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=14, color=MUTED))
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def horizontal_bars(df: pd.DataFrame, label_col: str, value_col: str = "total") -> go.Figure:
    """Sorted horizontal bars — best for comparing categories / methods."""
    if df.empty:
        return empty_figure()
    data = df.sort_values(value_col, ascending=True)
    share = data[value_col] / data[value_col].sum() * 100
    fig = go.Figure(
        go.Bar(
            x=data[value_col],
            y=data[label_col],
            orientation="h",
            marker_color=_accent(),
            text=[f"{CURRENCY_SYMBOL}{v:,.0f}" for v in data[value_col]],
            textposition="outside",
            cliponaxis=False,
            customdata=share,
            hovertemplate=(
                f"<b>%{{y}}</b><br>{CURRENCY_SYMBOL}%{{x:,.2f}}"
                "<br>%{customdata:.1f}% of total<extra></extra>"
            ),
        )
    )
    height = max(180, 38 * len(data) + 40)
    _base_layout(fig, height)
    fig.update_xaxes(visible=False, range=[0, data[value_col].max() * 1.42])
    fig.update_yaxes(tickprefix="", gridcolor="rgba(0,0,0,0)", ticksuffix="  ")
    return fig


def monthly_bars(trend: pd.DataFrame, highlight_last: bool = True) -> go.Figure:
    """Spending per month as columns; the latest month is emphasised."""
    if trend.empty:
        return empty_figure()
    colors = [_accent()] * len(trend)
    if highlight_last and len(trend) > 1:
        colors = [_accent_alpha(0.45)] * (len(trend) - 1) + [_accent()]
    fig = go.Figure(
        go.Bar(
            x=trend["month"],
            y=trend["total"],
            marker_color=colors,
            customdata=trend["count"],
            hovertemplate=(
                f"<b>%{{x|%B %Y}}</b><br>{_money_hover}"
                "<br>%{customdata} transactions<extra></extra>"
            ),
        )
    )
    _base_layout(fig, 300)
    fig.update_xaxes(tickformat="%b<br>%Y", dtick="M1")
    return fig


def daily_trend(daily: pd.DataFrame, rolling_days: int = 7) -> go.Figure:
    """Daily spending (bars) with a rolling-average line on the same axis."""
    if daily.empty or daily["total"].sum() == 0:
        return empty_figure()
    rolling = daily["total"].rolling(rolling_days, min_periods=1).mean()
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=daily["date"],
            y=daily["total"],
            name="Daily total",
            marker_color=_accent_alpha(0.55),
            hovertemplate=f"%{{x|%a, %d %b %Y}}<br>{_money_hover}<extra>Daily</extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["date"],
            y=rolling,
            name=f"{rolling_days}-day average",
            mode="lines",
            line=dict(color=_secondary(), width=2),
            hovertemplate=f"{_money_hover}<extra>{rolling_days}-day avg</extra>",
        )
    )
    _base_layout(fig, 300, show_legend=True)
    fig.update_layout(hovermode="x unified", bargap=0.25, barcornerradius=2)
    return fig


def weekday_bars(weekday: pd.DataFrame) -> go.Figure:
    if weekday["average"].sum() == 0:
        return empty_figure()
    fig = go.Figure(
        go.Bar(
            x=[day[:3] for day in weekday["weekday"]],
            y=weekday["average"],
            marker_color=_accent(),
            customdata=weekday["weekday"],
            hovertemplate=f"<b>%{{customdata}}</b><br>Avg {_money_hover}<extra></extra>",
        )
    )
    return _base_layout(fig, 280)


def month_comparison_bars(table: pd.DataFrame, label_a: str, label_b: str) -> go.Figure:
    """Grouped bars: two months side by side for each category."""
    if table.empty:
        return empty_figure()
    fig = go.Figure()
    for label, color in ((label_a, "rgba(128,128,128,0.55)"), (label_b, _accent())):
        if label not in table:
            continue
        fig.add_trace(
            go.Bar(
                x=table["category"],
                y=table[label],
                name=pd.Period(label).strftime("%b %Y"),
                marker_color=color,
                hovertemplate=f"<b>%{{x}}</b><br>{_money_hover}<extra>%{{fullData.name}}</extra>",
            )
        )
    _base_layout(fig, 320, show_legend=True)
    fig.update_layout(barmode="group", bargroupgap=0.08)
    return fig
