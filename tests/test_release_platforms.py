"""Release targets: only Windows and Android apps are built and published (since 2.0.0)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
NOTES = (ROOT / ".github/release-notes.md").read_text(encoding="utf-8")
BUILD = json.loads((ROOT / "desktop/package.json").read_text(encoding="utf-8"))["build"]


def test_desktop_job_builds_windows_only() -> None:
    matrix = WORKFLOW[WORKFLOW.index("matrix:") : WORKFLOW.index("defaults:")]
    assert matrix.count("- name:") == 1
    assert "- name: Windows" in matrix
    assert "--win" in matrix
    for gone in ("macos-latest", "--mac", "--linux", ".dmg", ".AppImage", "xvfb"):
        assert gone not in WORKFLOW, gone


def test_publish_job_still_needs_windows_and_android() -> None:
    assert "needs: [desktop, android, android-smoke]" in WORKFLOW


def test_electron_builder_has_no_macos_or_linux_targets() -> None:
    assert "win" in BUILD
    for gone in ("mac", "dmg", "linux", "appImage"):
        assert gone not in BUILD, gone


def test_release_notes_offer_only_windows_and_android_downloads() -> None:
    assert "-Windows-Setup.exe" in NOTES
    assert "-Android.apk" in NOTES
    assert ".dmg" not in NOTES
    assert ".AppImage" not in NOTES
