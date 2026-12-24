"""Add the branded startup splash (spec §6) to the Windows app's page.

``npm run dump`` (``dump-stlite-desktop-artifacts``) generates ``desktop/build/index.html``
from stlite's own template, which has no hook for a custom loading screen. This script runs
right after it (see the ``dump`` script in ``desktop/package.json``) and inserts the same
splash the Android/web page uses (``web/splash.html``), fed by the app's real startup events.

It only edits the generated page: no app data, identifiers or settings are touched.
Safe to run more than once.

Usage:
    python scripts/brand_desktop.py [path/to/desktop/build/index.html]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_web import ROOT, WEB  # noqa: E402

PAGE = ROOT / "desktop" / "build" / "index.html"
TITLE = "Smart Expense Tracker"
MARKER = "<!-- smart-expense-splash -->"

# Forward the runtime's real startup events (sent by the Node.js worker through the
# preload's nodeJsWorkerAPI) to the splash, and hide stlite's technical progress toasts.
DESKTOP_GLUE = """
<style>
  /* Startup progress is shown on the splash; keep error toasts for diagnostics. */
  .Toastify__toast:not(.Toastify__toast--error) { display: none !important; }
</style>
<script>
  (() => {
    const splash = window.smartExpenseSplash;
    const api = window.nodeJsWorkerAPI;
    if (!splash || !api || typeof api.onMessage !== "function") return;
    splash.connect();
    api.onMessage((message) => {
      if (!message || typeof message !== "object") return;
      const data = message.data || {};
      if (message.type === "event:loadProgress") splash.progress(data.message);
      else if (message.type === "event:loadFinished") splash.finished();
      else if (message.type === "event:loadError") splash.error(data.error);
    });
  })();
</script>
"""


def splash_markup() -> str:
    """The shared splash, without the web-only hint text."""
    return (WEB / "splash.html").read_text(encoding="utf-8").replace("__SPLASH_TEXT__", "")


def brand(html: str) -> str:
    """Return the page with the splash and app title. Unchanged if already branded."""
    if MARKER in html:
        return html
    if "<body>" not in html or html.count("<body>") != 1:
        raise ValueError("Unexpected stlite page: no single <body> tag to attach the splash to")
    block = f"{MARKER}\n{splash_markup()}\n{DESKTOP_GLUE}"
    html = html.replace("<body>", f"<body>\n{block}", 1)
    # The window shows the page title until Streamlit sets its own.
    return re.sub(r"<title>.*?</title>", f"<title>{TITLE}</title>", html, count=1, flags=re.S)


def main(page: Path = PAGE) -> None:
    if not page.is_file():
        raise SystemExit(f"{page} not found: run `npm run dump` in desktop/ first")
    page.write_text(brand(page.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Added the startup splash to {page}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else PAGE)
