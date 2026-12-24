"""Branded startup splash (spec §6): shared markup, the Android/web page and the Windows page."""

from __future__ import annotations

import importlib.util
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPLASH = (ROOT / "web" / "splash.html").read_text(encoding="utf-8")
SVG = "{http://www.w3.org/2000/svg}"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_web = _load("build_web")
brand_desktop = _load("brand_desktop")

# A page shaped like the one `npm run dump` generates (stlite desktop's template).
STLITE_PAGE = """<!DOCTYPE html>
<html lang="en">
  <head>
    <title>Stlite Desktop</title>
    <script type="module" crossorigin src="/assets/index.js"></script>
  </head>
  <body>
    <div id="root"></div>
  </body>
</html>
"""


def _shapes(svg_text: str) -> list[tuple[str, tuple]]:
    """Drawing elements and their geometry, ignoring ids, classes and gradient names."""
    root = ET.fromstring(svg_text)
    keep = ("x", "y", "width", "height", "rx", "cx", "cy", "r", "d", "transform")
    return [
        (el.tag.replace(SVG, ""), tuple(el.get(k) for k in keep))
        for el in root.iter()
        if el.tag.replace(SVG, "") in {"rect", "circle", "path"}
    ]


# --- Shared splash -------------------------------------------------------------------------


def test_splash_logo_is_the_concept_2_mark() -> None:
    inline = re.search(r"<svg viewBox=.*?</svg>", SPLASH, re.S).group(0)
    inline = inline.replace("<svg ", f'<svg xmlns="{SVG[1:-1]}" ', 1)
    mark = (ROOT / "assets" / "logo-mark.svg").read_text(encoding="utf-8")
    assert _shapes(inline) == _shapes(mark)


def test_splash_has_brand_tagline_and_no_technical_text() -> None:
    assert "<h1>Smart Expense</h1>" in SPLASH
    assert "Take control of your money." in SPLASH
    visible = re.sub(r"<script>.*?</script>|<style.*?</style>|<!--.*?-->", "", SPLASH, flags=re.S)
    for technical in ("Pyodide", "Installing packages", "Booting", "Mounting", "stlite"):
        assert technical not in visible


def test_splash_progress_is_event_driven_only() -> None:
    script = re.search(r"<script>(.*?)</script>", SPLASH, re.S).group(1)
    # No timer advances the bar: the only timeouts are the slow notice and the fade-out removal.
    assert "setInterval" not in script
    assert script.count("setTimeout") == 2
    assert "requestAnimationFrame" not in script
    # Technical messages still reach the developer console.
    assert 'console.info("[startup]"' in script
    assert 'console.error("[startup] failed"' in script


def test_splash_respects_reduced_motion_and_has_error_retry() -> None:
    assert "@media (prefers-reduced-motion: reduce)" in SPLASH
    assert "animation: none !important" in SPLASH
    assert "couldn't start" in SPLASH
    assert SPLASH.count("data-sp-retry") >= 2  # error state and slow-start notice
    assert "location.reload()" in SPLASH


def test_splash_waits_for_the_real_page_not_placeholders() -> None:
    # Streamlit's skeleton and empty element containers appear long before the dashboard.
    assert '[data-testid="stAppSkeleton"]' in SPLASH
    assert "${MAIN} h1" in SPLASH


# --- Android / web page ------------------------------------------------------------------


@pytest.mark.parametrize("hint", ["", build_web.WEB_SPLASH])
def test_page_includes_splash_and_wires_runtime_events(hint: str) -> None:
    html = build_web.render_index({"entrypoint": "app.py"}, "./stlite", False, hint)
    assert "__SPLASH" not in html
    assert html.count('id="sp"') == 1
    assert 'id="splash"' not in html  # the old plain splash is gone
    assert "config.disableProgressToasts = true" in html
    for event in ("loadProgress", "loadFinished", "loadError"):
        assert f'kernel.addEventListener("{event}"' in html
    assert "splash.connect()" in html
    if hint:
        assert hint in html


def test_android_page_has_no_extra_hint() -> None:
    assert _load("build_mobile").SPLASH == ""


# --- Windows page ------------------------------------------------------------------------


def test_desktop_page_gets_splash_title_and_event_glue() -> None:
    html = brand_desktop.brand(STLITE_PAGE)
    assert html.count('id="sp"') == 1
    assert "<title>Smart Expense Tracker</title>" in html
    assert "__SPLASH_TEXT__" not in html
    assert "nodeJsWorkerAPI" in html
    for event in ("event:loadProgress", "event:loadFinished", "event:loadError"):
        assert event in html
    # The splash comes before the app root so it paints first.
    assert html.index('id="sp"') < html.index('id="root"')
    # stlite's technical progress toasts are hidden; error toasts stay for diagnostics.
    assert ".Toastify__toast:not(.Toastify__toast--error)" in html


def test_desktop_branding_is_idempotent() -> None:
    once = brand_desktop.brand(STLITE_PAGE)
    assert brand_desktop.brand(once) == once


def test_desktop_branding_refuses_an_unexpected_page() -> None:
    with pytest.raises(ValueError):
        brand_desktop.brand("<html><head></head></html>")


def test_desktop_branding_edits_only_the_given_page(tmp_path: Path) -> None:
    page = tmp_path / "index.html"
    page.write_text(STLITE_PAGE, encoding="utf-8")
    brand_desktop.main(page)
    assert 'id="sp"' in page.read_text(encoding="utf-8")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["index.html"]


def test_desktop_dump_runs_the_branding_step() -> None:
    package = json.loads((ROOT / "desktop" / "package.json").read_text(encoding="utf-8"))
    assert package["scripts"]["dump"] == (
        "dump-stlite-desktop-artifacts && python ../scripts/brand_desktop.py"
    )
    # Identity is unchanged (CLAUDE.md data-safety table).
    assert package["name"] == "smart-expense-tracker"
    assert package["productName"] == "Smart Expense Tracker"
    assert package["build"]["appId"] == "io.github.arunvignesh07.smartexpensetracker"
