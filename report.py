"""Downloadable monthly reports (HTML and CSV).

The HTML report is a single self-contained file: it opens in any browser
and can be printed or saved as PDF from there. All user-entered text is
escaped with ``html.escape`` so descriptions can't inject markup.
"""

from __future__ import annotations

from datetime import datetime
from html import escape

import pandas as pd

from config import APP_NAME, CURRENCY_SYMBOL


def _money(value: float) -> str:
    return f"{CURRENCY_SYMBOL}{value:,.2f}"


def monthly_summary_csv(report: dict) -> bytes:
    """Category breakdown of one month as CSV."""
    table = report["categories"].rename(
        columns={
            "category": "Category",
            "total": "Total",
            "count": "Transactions",
            "average": "Average",
            "share_pct": "Share %",
        }
    )
    table = table.round(2)
    return table.to_csv(index=False).encode("utf-8-sig")


def monthly_report_html(report: dict) -> str:
    """Render the dict from ``analytics.monthly_report`` as an HTML page."""
    change = report["change_pct"]
    change_text = (
        "n/a (no data last month)" if change is None else f"{change:+.1f}% vs previous month"
    )

    category_rows = "".join(
        f"<tr><td>{escape(str(r.category))}</td><td class='num'>{_money(r.total)}</td>"
        f"<td class='num'>{int(r.count)}</td><td class='num'>{r.share_pct:.1f}%</td></tr>"
        for r in report["categories"].itertuples()
    )
    method_rows = "".join(
        f"<tr><td>{escape(str(r.payment_method))}</td><td class='num'>{_money(r.total)}</td>"
        f"<td class='num'>{int(r.count)}</td></tr>"
        for r in report["payment_methods"].itertuples()
    )
    txn_rows = "".join(
        f"<tr><td>{r.expense_date:%d %b}</td><td>{escape(str(r.description))}</td>"
        f"<td>{escape(str(r.category))}</td><td>{escape(str(r.payment_method))}</td>"
        f"<td class='num'>{_money(r.amount)}</td></tr>"
        for r in report["transactions"].itertuples()
    )
    title = f"Expense report — {report['label']}"
    generated = datetime.now().strftime("%d %b %Y, %H:%M")

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<style>
  body {{ font-family: system-ui, -apple-system, "Segoe UI", sans-serif; color:#191919;
         max-width: 860px; margin: 2rem auto; padding: 0 1rem; line-height: 1.45; }}
  h1 {{ margin-bottom: .2rem; }} .muted {{ color:#666; }}
  .kpis {{ display:grid; grid-template-columns: repeat(auto-fit,minmax(160px,1fr)); gap:.75rem; margin:1.5rem 0; }}
  .kpi {{ border:1px solid #e3e6eb; border-radius:10px; padding:.8rem 1rem; }}
  .kpi b {{ display:block; font-size:1.35rem; margin-top:.2rem; }}
  .kpi span {{ font-size:.75rem; text-transform:uppercase; letter-spacing:.05em; color:#666; }}
  table {{ width:100%; border-collapse:collapse; margin:.5rem 0 1.5rem; font-size:.92rem; }}
  th, td {{ text-align:left; padding:.45rem .5rem; border-bottom:1px solid #eceff3; }}
  th {{ background:#f5f7fa; }} .num {{ text-align:right; font-variant-numeric: tabular-nums; }}
  .wrap {{ overflow-x:auto; }}
  @media print {{ body {{ margin: 0; }} }}
</style></head><body>
<h1>{escape(title)}</h1>
<div class="muted">{escape(APP_NAME)} · generated {generated}</div>
<div class="kpis">
  <div class="kpi"><span>Total spent</span><b>{_money(report["total"])}</b></div>
  <div class="kpi"><span>Transactions</span><b>{report["count"]}</b></div>
  <div class="kpi"><span>Avg. per day</span><b>{_money(report["average_daily"])}</b></div>
  <div class="kpi"><span>Top category</span><b>{escape(str(report["top_category"] or "—"))}</b></div>
</div>
<p><b>Change:</b> {escape(change_text)} (previous month: {_money(report["previous_total"])}).</p>
<h2>By category</h2>
<div class="wrap"><table><tr><th>Category</th><th class="num">Total</th><th class="num">Txns</th><th class="num">Share</th></tr>{category_rows}</table></div>
<h2>By payment method</h2>
<div class="wrap"><table><tr><th>Method</th><th class="num">Total</th><th class="num">Txns</th></tr>{method_rows}</table></div>
<h2>All transactions</h2>
<div class="wrap"><table><tr><th>Date</th><th>Description</th><th>Category</th><th>Payment</th><th class="num">Amount</th></tr>{txn_rows}</table></div>
</body></html>"""


def report_filename(report: dict, extension: str) -> str:
    stamp = pd.Timestamp(report["year"], report["month"], 1).strftime("%Y-%m")
    return f"expense_report_{stamp}.{extension}"
