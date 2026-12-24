"""End-to-end smoke test for the packaged desktop app.

Launches the real app, drives it through Chrome DevTools Protocol with
Playwright, and checks that:

* it opens an existing database made by v1.2.0 (``tests/fixtures``) and keeps
  every record (V2 data preservation),
* the branded splash hands over to the dashboard, with no technical startup toasts,
* every page and Settings section renders without a Python exception,
* adding an expense, saving preferences and creating a backup work on real disk,
* everything is still there after the app is closed and started again,
* Reset Application deletes the expenses (keeping categories and preferences), and
  restoring its safety backup brings every record back,
* the app makes no internet requests (it must work fully offline).

Usage (the command that starts the app, e.g. the .exe):

    python tests/e2e/smoke_desktop.py "dist/win-unpacked/Smart Expense Tracker.exe"

Requires ``pip install playwright`` (no browser download needed: we connect
to the app's own Chromium). Screenshots are written to ``SMOKE_OUT``. The app runs
with its own temporary ``--user-data-dir``, never the real one.
"""

from __future__ import annotations

import atexit
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

PORT = 9333
TIMEOUT_MS = 240_000
PAGES = ["Dashboard", "Transactions", "Analytics", "Reports", "Categories", "Settings"]
SECTIONS = ["Customization", "Categories", "Data & Privacy", "Storage", "About"]
MARKER = "Desktop smoke test"
# A database written by v1.2.0 itself (see tests/test_upgrade.py).
FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "v1_2_0_expenses.db"
V12_EXPENSES = 112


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
    if label == "Add Expense":  # reached from the header action, not the sidebar
        page.locator(".st-key-header_add button").click()
        heading = "Add expense"
    else:
        link = page.locator('[data-testid="stSidebarNav"]').get_by_text(label, exact=True)
        expand = page.locator('[data-testid="stExpandSidebarButton"]')
        if expand.count() and expand.first.is_visible():  # sidebar starts collapsed when narrow
            expand.first.click()
            page.wait_for_timeout(600)
        link.click()
        heading = label
    page.locator(".set-header").get_by_text(heading, exact=True).wait_for(timeout=TIMEOUT_MS)
    page.wait_for_timeout(1000)


def settings_section(page, name: str) -> None:
    page.locator(".st-key-settings_section").get_by_text(name, exact=True).click()
    page.wait_for_timeout(1500)


def fill(page, key: str, text: str) -> None:
    box = page.locator(f".st-key-{key} input")
    box.fill(text)
    box.press("Enter")
    page.wait_for_timeout(800)


def ready(page, failures: list[str], label: str) -> None:
    """Wait for the dashboard; the splash must be gone and no startup toast showing."""
    page.locator(".set-header").first.wait_for(timeout=TIMEOUT_MS)
    page.wait_for_function("() => !document.getElementById('sp')", timeout=30_000)
    toasts = page.evaluate(
        "[...document.querySelectorAll('.Toastify__toast')].filter(t => t.offsetParent)"
        ".map(t => t.textContent.slice(0, 80))"
    )
    if toasts:
        failures.append(f"{label}: startup toasts visible: {toasts}")
    if page.title() != "Smart Expense Tracker":
        failures.append(f"{label}: window title is {page.title()!r}")


def expect_count(page, count: int) -> None:
    go_to(page, "Transactions")
    expect(page.get_by_text(f"{count:,} transactions").first).to_be_visible(timeout=30_000)


def shot(page, path: Path) -> None:
    """Screenshots are evidence only: a slow capture must not fail the run."""
    try:
        page.screenshot(path=str(path), timeout=15_000, animations="disabled")
    except Exception as exc:  # noqa: BLE001
        print(f"  (screenshot {path.name} skipped: {str(exc).splitlines()[0][:80]})")


def _rows(path: Path, where: str = "") -> tuple[list, list]:
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as conn:
        expenses = conn.execute(f"SELECT * FROM expenses {where} ORDER BY id").fetchall()
        categories = conn.execute("SELECT * FROM categories ORDER BY id").fetchall()
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    return expenses, categories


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
    data = user_data / "data"  # the app's /home/pyodide/data mount (desktop/package.json)
    data.mkdir()
    shutil.copy2(FIXTURE, data / "expenses.db")  # start from a v1.2.0 database
    internet: list[str] = []
    failures: list[str] = []

    def record(request) -> None:
        url = request.url
        if url.startswith(("http://", "https://")) and not any(
            host in url for host in ("127.0.0.1", "localhost", "stlite.invalid")
        ):
            internet.append(url)

    def check(step: str, action) -> None:
        try:
            action()
            print(f"  ok: {step}")
        except Exception as exc:  # noqa: BLE001 - report every failed step, then continue
            failures.append(f"{step}: {exc}".splitlines()[0][:300])
            page.screenshot(path=str(out / f"failed-{len(failures)}.png"))

    with sync_playwright() as playwright:
        # First run: open v1.2 data, add an expense, save preferences, back up, visit everything.
        started = time.time()
        proc = launch(command, user_data)
        browser, page = first_window(playwright)
        page.on("request", record)
        ready(page, failures, "launch 1")
        print(f"launch 1: ready in {time.time() - started:.1f}s")

        check("v1.2 data opened", lambda: expect_count(page, V12_EXPENSES))

        def add() -> None:
            go_to(page, "Add Expense")
            page.get_by_label("Amount (₹)").fill("654.32")
            page.get_by_label("Description").fill(MARKER)
            page.get_by_role("button", name="Save expense").click()
            expect(page.get_by_text(MARKER, exact=True).first).to_be_visible(timeout=30_000)

        check("add an expense", add)

        for label in PAGES:
            go_to(page, label)
            sections = SECTIONS if label == "Settings" else [None]
            for section in sections:
                if section:
                    settings_section(page, section)
                errors = page.locator('[data-testid="stException"]').count()
                name = f"{label}/{section}" if section else label
                print(f"  {name:<24} exceptions={errors}")
                if errors:
                    failures.append(f"{name} shows {errors} exception(s)")
                page.screenshot(path=str(out / f"{name.lower().replace('/', '-')}.png"))

        def save_preferences() -> None:
            go_to(page, "Settings")
            settings_section(page, "Customization")
            page.get_by_text("Save preferences", exact=True).click()
            page.get_by_text("Preferences saved").first.wait_for(timeout=30_000)

        def create_backup() -> None:
            go_to(page, "Settings")
            settings_section(page, "Storage")
            page.locator(".st-key-backup_create button").click()
            for _ in range(60):
                if list((data / "backups").glob("expenses-*.db")):
                    return
                time.sleep(0.5)
            raise AssertionError("no backup file was written")

        check("save preferences", save_preferences)
        check("create a backup", create_backup)
        stop(browser, proc)

        # Second run: everything was saved to disk; then reset and undo it.
        started = time.time()
        proc = launch(command, user_data)
        browser, page = first_window(playwright)
        page.on("request", record)
        ready(page, failures, "launch 2")
        print(f"launch 2: ready in {time.time() - started:.1f}s")

        def survived() -> None:
            expect_count(page, V12_EXPENSES + 1)
            search = page.get_by_placeholder("Search description or notes…")
            search.fill(MARKER)
            search.press("Enter")
            expect(page.get_by_text("1 transactions").first).to_be_visible(timeout=30_000)
            assert (data / "settings.json").is_file(), "settings.json missing"

        check("data and preferences survived a restart", survived)
        shot(page, out / "after-restart.png")

        def reset() -> None:
            go_to(page, "Settings")
            settings_section(page, "Data & Privacy")
            page.get_by_text("Reset application", exact=True).first.click()
            fill(page, "reset_confirm_text", "DELETE ALL DATA")
            page.locator(".st-key-reset_open button").click()
            page.locator(".st-key-reset_final button").click()
            page.wait_for_timeout(3000)
            go_to(page, "Dashboard")
            page.get_by_text("No expenses yet").first.wait_for(timeout=30_000)
            assert (data / "settings.json").is_file(), "reset removed settings.json"
            assert list((data / "backups").glob("*-pre-reset*.db")), "no pre-reset backup"

        def undo_reset() -> None:
            go_to(page, "Settings")
            settings_section(page, "Storage")
            page.get_by_text("Restore this backup", exact=True).first.click()
            fill(page, "backup_confirm_restore", "RESTORE")
            page.locator(".st-key-backup_restore button").click()
            page.wait_for_timeout(3000)
            expect_count(page, V12_EXPENSES + 1)

        check("reset application", reset)
        shot(page, out / "after-reset.png")
        check("restore the pre-reset backup", undo_reset)
        shot(page, out / "after-undo.png")
        stop(browser, proc)

    # Every v1.2 record is still exactly as v1.2 wrote it.
    try:
        old_expenses, old_categories = _rows(FIXTURE)
        new_expenses, new_categories = _rows(data / "expenses.db", f"WHERE id <= {V12_EXPENSES}")
        assert new_expenses == old_expenses, "v1.2 expenses changed"
        assert new_categories[: len(old_categories)] == old_categories, "v1.2 categories changed"
        print("  v1.2 records identical")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"v1.2 records: {exc}")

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
