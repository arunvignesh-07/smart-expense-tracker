"""Concept 2 Wallet + Analytics logo (spec §5): assets, icons and theme-aware wordmark."""

from __future__ import annotations

import importlib.util
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SVG = "{http://www.w3.org/2000/svg}"
LOGOS = ("logo.svg", "logo-dark.svg", "logo-mark.svg")
# Concept 2 palette: purple-to-blue wallet; the dark wordmark is lighter.
WALLET = ("#7c3aed", "#2563eb")
DARK_TEXT = ("#a78bfa", "#60a5fa")


def _build_web():
    spec = importlib.util.spec_from_file_location("build_web", ROOT / "scripts" / "build_web.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _png(path: Path) -> tuple[int, int, int]:
    data = path.read_bytes()[:32]
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    width, height = struct.unpack(">II", data[16:24])
    return width, height, data[25]


@pytest.mark.parametrize("name", [*LOGOS, "icon.svg", "icon-full.svg"])
def test_logo_sources_are_valid_concept_2_svgs(name: str) -> None:
    text = (ASSETS / name).read_text(encoding="utf-8")
    root = ET.fromstring(text)  # well-formed
    assert root.tag == f"{SVG}svg"
    for colour in WALLET:  # the gradient wallet is in every variant
        assert colour in text
    assert "<image" not in text and "href" not in text  # self-contained, no external files


def test_dark_wordmark_is_lighter_and_only_text_differs() -> None:
    light = (ASSETS / "logo.svg").read_text(encoding="utf-8")
    dark = (ASSETS / "logo-dark.svg").read_text(encoding="utf-8")
    assert all(c in dark for c in DARK_TEXT) and not any(c in light for c in DARK_TEXT)
    assert "Smart Expense" in light and "Smart Expense" in dark
    # Same wallet artwork in both; only the text gradient changes.
    assert light.split("</defs>")[1] == dark.split("</defs>")[1]


def test_logos_are_shipped_with_the_app() -> None:
    files = _build_web().APP_FILES
    for name in LOGOS:
        assert f"assets/{name}" in files


@pytest.mark.parametrize(
    ("path", "size", "transparent"),
    [
        ("desktop/resources/icon.png", 512, True),  # rounded tile
        ("mobile/assets/icon-only.png", 512, False),  # full-bleed: covers CI's icon background
        ("web/icons/icon-192.png", 192, True),
        ("web/icons/icon-512.png", 512, True),
        ("web/icons/icon-maskable-512.png", 512, False),
        ("web/icons/apple-touch-icon.png", 180, False),
        ("web/icons/favicon-48.png", 48, True),
        # Android launch screen: navy, like the startup splash (spec §6.1).
        ("mobile/assets/splash.png", 2732, False),
        ("mobile/assets/splash-dark.png", 2732, False),
    ],
)
def test_icon_pngs_keep_their_sizes(path: str, size: int, transparent: bool) -> None:
    width, height, colour_type = _png(ROOT / path)
    assert (width, height) == (size, size)
    # 6 = RGBA (has transparency); 2 = RGB (opaque, full-bleed icons).
    assert colour_type == (6 if transparent else 2)


def _logo_for_theme() -> None:
    from pathlib import Path

    import streamlit as st

    import app

    st.code(Path(app.logo_path()).name)


@pytest.mark.parametrize(("theme", "expected"), [(None, "logo.svg"), ("light", "logo.svg")])
def test_light_or_unknown_theme_uses_the_standard_wordmark(theme, expected, monkeypatch) -> None:
    import streamlit as st

    monkeypatch.setattr(type(st.context), "theme", property(lambda self: _Theme(theme)))
    at = AppTest.from_function(_logo_for_theme, default_timeout=30).run()
    assert not at.exception, at.exception
    assert at.code[0].value == expected


def test_dark_theme_uses_the_lighter_wordmark(monkeypatch) -> None:
    import streamlit as st

    monkeypatch.setattr(type(st.context), "theme", property(lambda self: _Theme("dark")))
    at = AppTest.from_function(_logo_for_theme, default_timeout=30).run()
    assert not at.exception, at.exception
    assert at.code[0].value == "logo-dark.svg"


class _Theme:
    def __init__(self, type_: str | None) -> None:
        self.type = type_


def test_app_starts_with_the_new_logo() -> None:
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception, at.exception
