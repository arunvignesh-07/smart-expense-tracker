"""Custom CSS injected into the Streamlit page.

Colours are mostly semi-transparent greys (``rgba(128,128,128,…)``) or
``inherit`` so the same CSS looks right in both the light and dark theme.
Media queries (``@media (max-width: …)``) adapt spacing for phones/tablets.
User preferences (accent, font size, compact mode, animations) are applied by
a small extra style block built from ``preferences.load()``.
"""

from __future__ import annotations

import streamlit as st

import preferences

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
    background: var(--set-accent-soft, rgba(47,132,230,0.13)); color: inherit; font-size: 0.75rem;
    font-weight: 600; margin-right: 0.35rem;
}

/* ---------- Header actions (top right, spec §2.1) ---------- */
/* On wide screens the action row sits on the same line as the page title. */
/* The action sits in Streamlit's header bar, just left of the ⋮ menu (theme switcher). */
.st-key-header_actions {
    /* Same layer as Streamlit's header (999990), below the sidebar/drawer (999991). */
    position: fixed; top: 0.7rem; right: 3.4rem; z-index: 999990; width: auto !important;
}
.st-key-header_actions button { min-height: 2.4rem; }

/* ---------- Mobile navigation (spec §2.2) ---------- */
/* Desktop and tablets: no bottom bar. */
.st-key-bottom_nav { display: none !important; }

@media (max-width: 640px) {
    /* Top bar, left: tapping the logo opens the drawer (the sidebar, which Streamlit
       shows as a slide-in overlay on phones). The drawer button's tap area is stretched
       over the logo; its chevron stays visible at the right end as a hint. */
    [data-testid="stHeaderLogo"] { max-width: 36vw; height: auto; }
    /* The logo is a link; let taps fall through to the drawer button over it. */
    [data-testid="stHeaderLogoContainer"] { pointer-events: none; }
    [data-testid="stExpandSidebarButton"] {
        position: absolute; left: 0; top: 0; height: 100%; z-index: 2;
        width: calc(36vw + 3.4rem); justify-content: flex-end; padding-right: 0.2rem;
        background: transparent !important;
    }
    /* Top bar, right: the ⋮ menu (theme switcher) pinned to the corner ... */
    [data-testid="stMainMenu"] { position: fixed; top: 1.1rem; right: 0.6rem; }
    /* ... and the Add expense action just left of it. */
    .st-key-header_actions { top: 0.95rem; right: 3.1rem; }
    .st-key-header_actions button {
        min-height: 2.2rem !important; padding: 0.2rem 0.75rem;
    }
    /* Short "Add" label on phones; the full "Add expense" text stays readable by
       screen readers (font-size 0 keeps it in the accessibility tree). */
    .st-key-header_actions button p { font-size: 0; }
    .st-key-header_actions button p::after { content: "Add"; font-size: 0.9rem; }

    /* Bottom navigation: fixed, full width, above the Android gesture area. */
    .st-key-bottom_nav {
        display: flex !important; position: fixed; left: 0; right: 0; bottom: 0;
        z-index: 999989; gap: 0 !important;
        padding: 0.3rem 0.25rem calc(0.3rem + env(safe-area-inset-bottom));
        background: var(--secondary-background-color, #fff);
        border-top: 1px solid rgba(128,128,128,0.22);
        box-shadow: 0 -4px 14px rgba(0,0,0,0.06);
    }
    .st-key-bottom_nav > div { flex: 1 1 0; min-width: 0; }
    .st-key-bottom_nav a[data-testid="stPageLink-NavLink"] {
        flex-direction: column; justify-content: center; gap: 0.1rem;
        padding: 0.3rem 0.1rem; margin: 0; width: 100%; min-height: 3.2rem;
        border-radius: 0.6rem; text-align: center; background: transparent;
    }
    .st-key-bottom_nav a[data-testid="stPageLink-NavLink"] p {
        font-size: 0.72rem; line-height: 1.1; white-space: nowrap;
    }
    [class*="st-key-bn_on_"] a[data-testid="stPageLink-NavLink"] {
        color: var(--set-accent, #2f84e6) !important; background: var(--set-accent-soft);
    }
    [class*="st-key-bn_on_"] a[data-testid="stPageLink-NavLink"] p { font-weight: 700; }
    /* Keep page content clear of the bottom bar. */
    [data-testid="stMainBlockContainer"] { padding-bottom: 6rem !important; }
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


_COMPACT_CSS = """
/* Only on wide screens: phones and tablets need the top padding to clear the header bar. */
@media (min-width: 1025px) {
    [data-testid="stMainBlockContainer"] { padding-top: 1.4rem; padding-bottom: 2rem; }
}
[data-testid="stVerticalBlock"] { gap: 0.6rem; }
.set-header { margin-bottom: 0.7rem; }
.set-kpi { padding: 0.65rem 0.85rem; }
.set-kpi .value { font-size: 1.45rem; }
.set-kpi-grid { gap: 0.6rem; margin-bottom: 0.7rem; }
.set-txn { padding: 0.45rem 0.2rem; }
.stButton button, .stDownloadButton button, .stFormSubmitButton button { min-height: 2.4rem; }
"""

_NO_MOTION_CSS = "* { animation: none !important; transition: none !important; }"


def preference_css(prefs: preferences.Preferences) -> str:
    """CSS for the user's display preferences (pure function, easy to test)."""
    r, g, b = (int(prefs.accent_hex[i : i + 2], 16) for i in (1, 3, 5))
    parts = [
        f":root {{ --set-accent: {prefs.accent_hex}; --set-accent-soft: rgba({r},{g},{b},0.16); }}",
        f"html {{ font-size: {prefs.font_px}px; }}",
        f".set-kpi {{ border-top: 3px solid {prefs.accent_hex}; }}",
    ]
    if prefs.compact_mode:
        parts.append(_COMPACT_CSS)
    if not prefs.animations:
        parts.append(_NO_MOTION_CSS)
    return "\n".join(parts)


# On phones and narrow windows the sidebar is a slide-in drawer over the page (spec §2.3). Streamlit
# leaves it open after a page is chosen, so close it once a drawer link is tapped.
# Fixed script, no user input; runs once per page load (guarded by a flag).
_DRAWER_SCRIPT = """
<script>
(() => {
  if (window.__setDrawerAutoClose) return;
  window.__setDrawerAutoClose = true;
  document.addEventListener("click", (event) => {
    if (!event.target.closest('[data-testid="stSidebar"] a')) return;
    // Only when the sidebar lies over the page (a drawer: phones and narrow windows, where
    // Streamlit overlays it); a docked desktop sidebar stays open.
    const sidebar = document.querySelector('[data-testid="stSidebar"]');
    const main = document.querySelector('[data-testid="stMain"]');
    if (!sidebar || !main) return;
    if (main.getBoundingClientRect().left >= sidebar.getBoundingClientRect().right - 5) return;
    setTimeout(() => {
      document.querySelector('[data-testid="stSidebarCollapseButton"] button')?.click();
    }, 60);
  }, true);
})();
</script>
"""


def inject_styles() -> None:
    st.html(_CSS)
    st.html(_DRAWER_SCRIPT, unsafe_allow_javascript=True)
    st.html(f"<style>{preference_css(preferences.load())}</style>")
