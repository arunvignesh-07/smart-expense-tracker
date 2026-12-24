"""Build the fully offline web bundle used by the Android app (mobile/www).

Unlike the website, this bundle contains *everything* the app needs:
the stlite runtime, the Python runtime (Pyodide) with all required
packages, and a pre-installed site-packages snapshot (Streamlit, Plotly ...).
Nothing is downloaded when the app runs, so it works with no internet at all.

It reuses artifacts produced by the desktop build, which already resolved
and pre-installed every Python dependency:

    python scripts/stage_desktop.py
    (cd desktop && npm ci && npm run dump)      # -> desktop/build
    (cd mobile && npm ci)                       # -> @stlite/browser runtime
    python scripts/build_mobile.py              # -> mobile/www
"""

from __future__ import annotations

import re
import shutil
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_web import (  # noqa: E402
    APP_FILES,
    DATA_DIR,
    ROOT,
    WEB,
    copy_app_files,
    render_index,
    streamlit_config,
)

DESKTOP_BUILD = ROOT / "desktop" / "build"
STLITE_BUILD = ROOT / "mobile" / "node_modules" / "@stlite" / "browser" / "build"
OUT = ROOT / "mobile" / "www"
BRIDGE = ROOT / "mobile" / "download-bridge.js"
SNAPSHOT = "site-packages-snapshot.tar.gz"
# Android's build tools treat *.gz assets specially (the file does not reach
# the app intact), so the archive is shipped under a neutral name. The format
# is passed to Pyodide explicitly, so the extension does not matter.
SNAPSHOT_ASSET = "python-packages.bin"
SPLASH = ""  # the splash shows real startup stages; no extra hint needed offline


def _streamlit_version_in_snapshot(snapshot: Path) -> str:
    with tarfile.open(snapshot) as tar:
        for name in tar.getnames():
            match = re.search(r"/streamlit-([\d.]+)\.dist-info/?$", name)
            if match:
                return match.group(1)
    raise SystemExit("Streamlit not found in the site-packages snapshot")


def check_inputs() -> list[str]:
    """Fail early with a helpful message if a prerequisite is missing."""
    for path, hint in [
        (DESKTOP_BUILD / "pyodide" / "pyodide.mjs", "run the desktop dump first"),
        (DESKTOP_BUILD / SNAPSHOT, "run the desktop dump first"),
        (STLITE_BUILD / "stlite.js", "run `npm ci` in mobile/"),
    ]:
        if not path.exists():
            raise SystemExit(f"Missing {path} ({hint}).")

    # The runtime and the snapshot must contain the same Streamlit version.
    wheels = sorted((STLITE_BUILD / "wheels").glob("*.whl"))
    runtime = next(w.name for w in wheels if w.name.startswith("streamlit-"))
    runtime_version = runtime.split("-")[1]
    snapshot_version = _streamlit_version_in_snapshot(DESKTOP_BUILD / SNAPSHOT)
    if runtime_version != snapshot_version:
        raise SystemExit(
            f"Streamlit mismatch: @stlite/browser has {runtime_version}, "
            f"desktop snapshot has {snapshot_version}. Align the pinned versions."
        )
    return [w.name for w in wheels]


def build(out: Path = OUT) -> Path:
    wheels = check_inputs()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    shutil.copytree(STLITE_BUILD, out / "stlite", ignore=shutil.ignore_patterns("*.map", "*.d.ts"))
    shutil.copytree(DESKTOP_BUILD / "pyodide", out / "pyodide")
    shutil.copy2(DESKTOP_BUILD / SNAPSHOT, out / SNAPSHOT_ASSET)
    copy_app_files(out / "app")
    shutil.copytree(WEB / "icons", out / "icons")
    shutil.copy2(WEB / "manifest.webmanifest", out / "manifest.webmanifest")
    shutil.copy2(BRIDGE, out / BRIDGE.name)

    prebuilt = (DESKTOP_BUILD / "prebuilt-packages.txt").read_text(encoding="utf-8").split()
    wheel_urls = {
        "stliteLib": next(f"stlite/wheels/{w}" for w in wheels if w.startswith("stlite_lib-")),
        "streamlit": next(f"stlite/wheels/{w}" for w in wheels if w.startswith("streamlit-")),
    }
    mount_config = {
        "entrypoint": "app.py",
        "files": {rel: {"url": f"app/{rel}"} for rel in APP_FILES},
        "archives": [{"url": SNAPSHOT_ASSET, "format": "gztar", "options": {"extractDir": "/"}}],
        "requirements": [],
        "prebuiltPackageNames": prebuilt,
        "pyodideUrl": "pyodide/pyodide.mjs",
        "wheelUrls": wheel_urls,
        "idbfsMountpoints": [DATA_DIR],
        "env": {"EXPENSE_RUNTIME": "android"},
        "streamlitConfig": streamlit_config(),
    }
    html = render_index(mount_config, "./stlite", register_sw=False, splash=SPLASH)
    html = html.replace("</head>", f'  <script src="{BRIDGE.name}"></script>\n</head>', 1)
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / "404.html").write_text(html, encoding="utf-8")  # deep-link fallback

    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file()) / 1e6
    print(f"Built offline bundle -> {out} ({size:.0f} MB)")
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else OUT)
