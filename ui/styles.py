"""Custom CSS injected into the Streamlit page.

Colours are mostly semi-transparent greys (``rgba(128,128,128,…)``) or
``inherit`` so the same CSS looks right in both the light and dark theme.
Media queries (``@media (max-width: …)``) adapt spacing for phones/tablets.
"""

from __future__ import annotations

import streamlit as st

_CSS = """
<style>
/* ---------- Layout ---------- */
[data-testid="stMainBlockContainer"] {
    max-width: 1280px;
    padding-top: 2.2rem;
    padding-bottom: 3rem;
    animation: set-fade-in 0.35s ease-out;
}
@keyframes set-fade-in {
    from { opacity: 0; transform: translateY(6px); }
    to   { opacity: 1; transform: none; }
}
/* Never allow sideways scrolling of the page itself. */
[data-testid="stMain"] { overflow-x: hidden; }

/* ---------- Page header ---------- */
.set-header { margin: 0 0 1.25rem 0; }
.set-header h1 {
    font-size: 1.85rem; line-height: 1.2; margin: 0; padding: 0;
    letter-spacing: -0.02em;
}
.set-header p { margin: 0.3rem 0 0 0; opacity: 0.65; font-size: 0.98rem; }

/* ---------- KPI cards (CSS grid → auto-wraps on small screens) ---------- */
.set-kpi-wrap { container-type: inline-size; }  /* enables @container below */
.set-kpi-grid {
    display: grid;
    grid-template-columns: repeat(var(--cols, 4), minmax(0, 1fr));
    gap: 0.9rem;
    margin-bottom: 1.2rem;
}
/* Container queries react to the width of the content area (not the window),
   so the cards re-flow correctly whether or not the sidebar is open. */
@container (max-width: 860px) {
    .set-kpi-grid.cols-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@container (max-width: 560px) {
    .set-kpi-grid.cols-3 { grid-template-columns: 1fr; }
    .set-kpi-grid { gap: 0.6rem; }
}
@container (max-width: 300px) {
    .set-kpi-grid { grid-template-columns: 1fr !important; }
}
.set-kpi {
    border: 1px solid rgba(128,128,128,0.22);
    background: rgba(128,128,128,0.045);
    border-radius: 0.8rem;
    padding: 1rem 1.15rem;
    min-width: 0;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.set-kpi:hover { transform: translateY(-2px); box-shadow: 0 6px 18px rgba(0,0,0,0.08); }
.set-kpi .label {
    font-size: 0.78rem; font-weight: 600; text-transform: uppercase;
    letter-spacing: 0.06em; opacity: 0.6;
}
.set-kpi .value {
    font-size: 1.75rem; font-weight: 700; margin-top: 0.3rem;
    letter-spacing: -0.02em; white-space: nowrap; overflow: hidden;
    text-overflow: ellipsis; font-variant-numeric: tabular-nums;
}
.set-kpi .sub { font-size: 0.85rem; opacity: 0.7; margin-top: 0.2rem; }
.set-kpi .up   { color: #e8590c; font-weight: 600; }
.set-kpi .down { color: #2f9e44; font-weight: 600; }

/* ---------- Transaction list (mobile-friendly alternative to a table) ---------- */
.set-txn-list { display: flex; flex-direction: column; }
.set-txn {
    display: flex; align-items: center; justify-content: space-between;
    gap: 0.75rem; padding: 0.7rem 0.2rem;
    border-bottom: 1px solid rgba(128,128,128,0.16);
}
.set-txn:last-child { border-bottom: none; }
.set-txn .left { min-width: 0; }
.set-txn .desc {
    font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.set-txn .meta { font-size: 0.82rem; opacity: 0.62; margin-top: 0.1rem; }
.set-txn .amt {
    font-weight: 700; white-space: nowrap; font-variant-numeric: tabular-nums;
}
.set-chip {
    display: inline-block; padding: 0.05rem 0.5rem; border-radius: 999px;
    background: rgba(47,132,230,0.13); color: inherit; font-size: 0.75rem;
    font-weight: 600; margin-right: 0.35rem;
}

/* ---------- Section titles ---------- */
.set-section {
    font-size: 1.05rem; font-weight: 650; margin: 0.2rem 0 0.4rem 0;
}
.set-caption { font-size: 0.85rem; opacity: 0.62; margin-top: -0.2rem; margin-bottom: 0.4rem; }

/* ---------- Empty state ---------- */
.set-empty {
    text-align: center; padding: 2.5rem 1rem;
    border: 1px dashed rgba(128,128,128,0.35); border-radius: 0.8rem;
    margin-bottom: 1rem;
}
.set-empty .icon { font-size: 2.2rem; }
.set-empty h3 { margin: 0.4rem 0 0.2rem 0; }
.set-empty p { opacity: 0.65; margin: 0; }

/* ---------- Touch targets ---------- */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {
    min-height: 2.75rem;
    font-weight: 600;
}

/* ---------- Tablet ---------- */
@media (max-width: 1024px) {
    [data-testid="stMainBlockContainer"] {
        padding-top: 4.5rem; padding-left: 1.5rem; padding-right: 1.5rem;
    }
}

/* ---------- Phone ---------- */
@media (max-width: 640px) {
    [data-testid="stMainBlockContainer"] {
        padding: 4.5rem 0.85rem 2.5rem 0.85rem;
    }
    .set-header h1 { font-size: 1.45rem; }
    .set-header p { font-size: 0.9rem; }
    .set-kpi { padding: 0.8rem 0.85rem; }
    .set-kpi .value { font-size: 1.25rem; }
    .set-kpi .sub { font-size: 0.76rem; }
    .set-kpi:hover { transform: none; box-shadow: none; }
    /* Columns stack vertically on phones; keep the gap between them small. */
    [data-testid="stHorizontalBlock"] { gap: 0.75rem !important; }
    /* Full-width buttons are easier to tap. */
    .stButton button, .stDownloadButton button, .stFormSubmitButton button {
        width: 100%;
    }
}
@media (prefers-reduced-motion: reduce) {
    * { animation: none !important; transition: none !important; }
}
</style>
"""


def inject_styles() -> None:
    st.html(_CSS)
