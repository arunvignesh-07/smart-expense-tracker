"""Tests for the installable web-app build (scripts/build_web.py)."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("build_web", ROOT / "scripts" / "build_web.py")
build_web = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_web)


def _mount_config(html: str) -> dict:
    match = re.search(r"const config = (\{.*?\n\});", html, re.S)
    assert match, "mount config not found in index.html"
    return json.loads(match.group(1))


def test_every_app_module_is_shipped() -> None:
    """Guards against adding a module and forgetting the web build."""
    top_level = {p.name for p in ROOT.glob("*.py")}
    ui_modules = {p.relative_to(ROOT).as_posix() for p in (ROOT / "ui").rglob("*.py")}
    assert top_level | ui_modules <= set(build_web.APP_FILES)


def test_build_produces_installable_site(tmp_path: Path) -> None:
    out = build_web.build(tmp_path / "site")

    for name in ("index.html", "404.html", "sw.js", "manifest.webmanifest", ".nojekyll"):
        assert (out / name).exists(), name
    manifest = json.loads((out / "manifest.webmanifest").read_text(encoding="utf-8"))
    for icon in manifest["icons"]:
        assert (out / icon["src"]).exists()

    html = (out / "index.html").read_text(encoding="utf-8")
    assert "__" not in re.sub(r"__init__", "", html)  # every placeholder replaced
    config = _mount_config(html)
    assert config["entrypoint"] == "app.py"
    assert config["env"]["EXPENSE_DB_PATH"].startswith(config["idbfsMountpoints"][0])
    for rel, spec in config["files"].items():
        assert (out / spec["url"].split("?")[0]).exists(), rel
    assert config["streamlitConfig"]["theme.dark.primaryColor"]

    sw = (out / "sw.js").read_text(encoding="utf-8")
    assert "__BUILD_ID__" not in sw and "__PRECACHE__" not in sw


def test_build_id_changes_with_source(tmp_path: Path, monkeypatch) -> None:
    def build_id() -> str:
        sw = build_web.build(tmp_path / "s").joinpath("sw.js").read_text(encoding="utf-8")
        return re.search(r'const BUILD_ID = "(\w+)"', sw).group(1)

    first = build_id()
    assert build_id() == first  # deterministic
    monkeypatch.setattr(build_web, "REQUIREMENTS", [*build_web.REQUIREMENTS, "extra"])
    assert build_id() != first


def test_theme_menu_is_enabled() -> None:
    """The theme switcher lives in Streamlit's ⋮ menu; "minimal" would hide it."""
    assert build_web.streamlit_config()["client.toolbarMode"] == "viewer"
