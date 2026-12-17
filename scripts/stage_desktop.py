"""Copy the app's source files into ``desktop/`` before packaging.

The desktop app (``desktop/package.json``) bundles everything under
``desktop/app`` plus the Streamlit theme in ``desktop/.streamlit``. This
script refreshes those copies from the project root, so the Python code is
maintained in one place only.

Usage:
    python scripts/stage_desktop.py
    cd desktop && npm ci && npm run dump && npm run app:dist
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_web import APP_FILES, ROOT  # noqa: E402

DESKTOP = ROOT / "desktop"


def stage(desktop: Path = DESKTOP) -> None:
    app_dir = desktop / "app"
    config_dir = desktop / ".streamlit"
    for folder in (app_dir, config_dir):
        if folder.exists():
            shutil.rmtree(folder)
    for rel in APP_FILES:
        dst = app_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst)
    config_dir.mkdir(parents=True)
    shutil.copy2(ROOT / ".streamlit" / "config.toml", config_dir / "config.toml")
    print(f"Staged {len(APP_FILES)} files into {app_dir}")


if __name__ == "__main__":
    stage()
