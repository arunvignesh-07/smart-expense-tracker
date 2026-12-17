"""Build the installable web app (PWA) into ``site/``.

The web version runs the *same* Python code in the visitor's browser using
stlite (Streamlit compiled to WebAssembly via Pyodide). No server is needed:
``site/`` is a folder of static files that can be hosted anywhere, e.g.
GitHub Pages. Each visitor's expenses are stored in their own browser
(IndexedDB), so data never leaves their device.

Usage:
    python scripts/build_web.py            # build into ./site
    python -m http.server -d site 8000     # preview at http://localhost:8000
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
OUT = ROOT / "site"

STLITE_VERSION = "1.14.0"
# Packages installed in the browser. pandas comes prebuilt with Pyodide;
# plotly is pure Python and downloaded from PyPI.
REQUIREMENTS = ["pandas", "plotly==7.2.0"]
DATA_DIR = "/home/pyodide/data"  # persisted to the browser's IndexedDB

APP_FILES = [
    "app.py",
    "config.py",
    "database.py",
    "expense.py",
    "analytics.py",
    "report.py",
    "importer.py",
    "sample_data.py",
    "assets/logo.svg",
    *sorted(str(p.relative_to(ROOT).as_posix()) for p in (ROOT / "ui").rglob("*.py")),
]
STATIC_FILES = [
    "manifest.webmanifest",
    "icons/icon-192.png",
    "icons/icon-512.png",
    "icons/icon-maskable-512.png",
    "icons/apple-touch-icon.png",
    "icons/favicon-48.png",
]


def flatten(table: dict, prefix: str = "") -> dict:
    """Turn nested TOML tables into Streamlit's dotted option names."""
    flat: dict = {}
    for key, value in table.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(flatten(value, f"{name}."))
        else:
            flat[name] = value
    return flat


def streamlit_config() -> dict:
    with open(ROOT / ".streamlit" / "config.toml", "rb") as fh:
        config = flatten(tomllib.load(fh))
    config.pop("browser.gatherUsageStats", None)  # not applicable in the browser
    return config


def build(out: Path = OUT) -> Path:
    """Assemble the static site into ``out`` and return it."""
    if out.exists():
        shutil.rmtree(out)
    (out / "app").mkdir(parents=True)

    # The build id changes whenever anything shipped to the browser changes,
    # so returning visitors always receive the new version.
    digest = hashlib.sha256(f"{STLITE_VERSION}|{REQUIREMENTS}|{DATA_DIR}".encode())
    for template in ("index.html", "sw.js"):
        digest.update((WEB / template).read_bytes())
    digest.update(json.dumps(streamlit_config(), sort_keys=True).encode())
    for rel in APP_FILES:
        src = ROOT / rel
        dst = out / "app" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        digest.update(rel.encode() + src.read_bytes())
    for rel in STATIC_FILES:
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(WEB / rel, dst)
        digest.update((WEB / rel).read_bytes())
    build_id = digest.hexdigest()[:12]

    mount_config = {
        "entrypoint": "app.py",
        "requirements": REQUIREMENTS,
        # ?v=<build id> makes browsers fetch fresh files after each release.
        "files": {rel: {"url": f"app/{rel}?v={build_id}"} for rel in APP_FILES},
        "idbfsMountpoints": [DATA_DIR],
        "env": {"EXPENSE_DB_PATH": f"{DATA_DIR}/expenses.db"},
        "streamlitConfig": streamlit_config(),
    }

    html = (WEB / "index.html").read_text(encoding="utf-8")
    html = html.replace("__STLITE_VERSION__", STLITE_VERSION)
    html = html.replace("__MOUNT_CONFIG__", json.dumps(mount_config, indent=2))
    (out / "index.html").write_text(html, encoding="utf-8")
    # GitHub Pages serves 404.html for unknown paths, so deep links such as
    # /add or /reports still open the app.
    (out / "404.html").write_text(html, encoding="utf-8")

    precache = ["./", "./index.html", *[f"./{p}" for p in STATIC_FILES]]
    precache += [f"./app/{rel}?v={build_id}" for rel in APP_FILES]
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    sw = sw.replace("__BUILD_ID__", build_id).replace("__PRECACHE__", json.dumps(precache))
    (out / "sw.js").write_text(sw, encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")  # serve files as-is on Pages

    print(f"Built web app {build_id} -> {out} ({len(APP_FILES)} Python/asset files)")
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else OUT)
