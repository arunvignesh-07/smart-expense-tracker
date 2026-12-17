"""End-to-end smoke test for the packaged desktop app.

Launches the real app, drives it through Chrome DevTools Protocol with
Playwright, and checks that:

* the app starts and every page renders without a Python exception,
* adding an expense works,
* the data is still there after the app is closed and started again,
* the app makes no internet requests (it must work fully offline).

Usage (the command that starts the app, e.g. the .exe):

    python tests/e2e/smoke_desktop.py "dist/win-unpacked/Smart Expense Tracker.exe"

Requires ``pip install playwright`` (no browser download needed: we connect
to the app's own Chromium). Screenshots are written to ``SMOKE_OUT``.
"""

from __future__ import annotations

import atexit
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

PORT = 9333
TIMEOUT_MS = 240_000
PAGES = ["Dashboard", "Transactions", "Analytics", "Reports", "Settings"]
MARKER = "Desktop smoke test"
SAVED_TEXT = "expenses saved privately on this device"


def _port_open() -> bool:
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1)
        return True
    except OSError:
        return False


def launch(command: list[str], user_data: Path) -> subprocess.Popen:
    if _port_open():
        raise RuntimeError(f"Port {PORT} is busy: close any running copy of the app first")
    proc = subprocess.Popen(
        [
            *command,
            f"--remote-debugging-port={PORT}",
            f"--user-data-dir={user_data}",
            # Keep rendering even when the window is hidden (CI, minimised).
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--disable-background-timer-throttling",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    atexit.register(proc.kill)  # never leave the app running if the test fails
    deadline = time.time() + 90
    while time.time() < deadline:
        if _port_open():
            return proc
        time.sleep(0.5)
    proc.kill()
    raise RuntimeError("The app did not open a debugging port within 90 s")


def first_window(playwright):
    browser = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}")
    for _ in range(120):
        pages = [
            page
            for context in browser.contexts
            for page in context.pages
            if not page.url.startswith("devtools://")
        ]
        if pages:
            return browser, pages[0]
        time.sleep(0.5)
    raise RuntimeError("The app did not open a window")


def go_to(page, label: str) -> None:
    page.locator('[data-testid="stSidebarNav"]').get_by_text(label, exact=True).click()
    heading = "Add expense" if label == "Add Expense" else label
    page.locator(".set-header").get_by_text(heading, exact=True).wait_for(timeout=TIMEOUT_MS)
    page.wait_for_timeout(1000)


def stop(browser, proc: subprocess.Popen) -> None:
    browser.close()
    proc.terminate()
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()
    for _ in range(40):  # wait until the app has fully exited
        if not _port_open():
            break
        time.sleep(0.5)
    time.sleep(2)


def main(command: list[str]) -> int:
    out = Path(os.environ.get("SMOKE_OUT", "smoke-screenshots"))
    out.mkdir(parents=True, exist_ok=True)
    user_data = Path(tempfile.mkdtemp(prefix="set-smoke-"))
    internet: list[str] = []
    failures: list[str] = []

    def record(request) -> None:
        url = request.url
        if url.startswith(("http://", "https://")) and not any(
            host in url for host in ("127.0.0.1", "localhost", "stlite.invalid")
        ):
            internet.append(url)

    with sync_playwright() as playwright:
        # First run: load data, add an expense, visit every page.
        started = time.time()
        proc = launch(command, user_data)
        browser, page = first_window(playwright)
        page.on("request", record)
        page.locator(".set-header").first.wait_for(timeout=TIMEOUT_MS)
        print(f"launch 1: ready in {time.time() - started:.1f}s")

        go_to(page, "Settings")
        page.get_by_role("button", name="Load sample data").click()
        page.get_by_text(SAVED_TEXT).first.wait_for(timeout=60_000)

        go_to(page, "Add Expense")
        page.get_by_label("Amount (₹)").fill("654.32")
        page.get_by_label("Description").fill(MARKER)
        page.get_by_role("button", name="Save expense").click()
        expect(page.get_by_text(MARKER, exact=True).first).to_be_visible(timeout=30_000)

        for label in PAGES:
            go_to(page, label)
            errors = page.locator('[data-testid="stException"]').count()
            print(f"  {label:<13} exceptions={errors}")
            if errors:
                failures.append(f"{label} page shows {errors} exception(s)")
            page.screenshot(path=str(out / f"{label.lower()}.png"))
        stop(browser, proc)

        # Second run: the expense must have been saved to disk.
        started = time.time()
        proc = launch(command, user_data)
        browser, page = first_window(playwright)
        page.on("request", record)
        page.locator(".set-header").first.wait_for(timeout=TIMEOUT_MS)
        print(f"launch 2: ready in {time.time() - started:.1f}s")
        go_to(page, "Transactions")
        search = page.get_by_placeholder("Search description or notes…")
        search.fill(MARKER)
        search.press("Enter")
        try:
            expect(page.get_by_text("1 transactions")).to_be_visible(timeout=30_000)
            print("  data survived a restart")
        except AssertionError:
            failures.append("the expense was not saved across restarts")
        page.screenshot(path=str(out / "after-restart.png"))
        stop(browser, proc)

    shutil.rmtree(user_data, ignore_errors=True)
    if internet:
        failures.append(f"the app contacted the internet: {sorted(set(internet))[:5]}")

    for failure in failures:
        print("FAIL:", failure)
    print("SMOKE TEST", "FAILED" if failures else "PASSED")
    return 1 if failures else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
