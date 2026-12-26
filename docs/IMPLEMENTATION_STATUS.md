# Implementation status: V2

Requirements: [PRODUCT_SPEC.md](PRODUCT_SPEC.md). Rules and decisions: [../CLAUDE.md](../CLAUDE.md).
Audit: [V2_AUDIT.md](V2_AUDIT.md). Last updated: 2026-12-24.

## Phases (spec §9)

| # | Phase | Status |
|---|---|---|
| 1 | Inspect architecture; document routes, tables, startup | ✅ Done ([V2_AUDIT.md](V2_AUDIT.md), [CLAUDE.md](../CLAUDE.md)) |
| 2 | Settings page and sections | ✅ Done (see Phase 2 notes) |
| 3 | Customization preferences + persistence (`settings.json`) | ✅ Done (see Phase 3 notes) |
| 4 | Storage Management, real measurements | ✅ Done (see Phase 4 notes) |
| 5 | Storage warning thresholds and in-app alerts | ✅ Done (see Phase 5 notes) |
| 6 | Reset Application | ✅ Done (see Phase 6 notes) |
| 7 | Desktop navigation and sidebar | ✅ Done (see Phase 7 notes) |
| 8 | Mobile top bar, bottom nav, logo drawer | ✅ Done (see Phase 8 notes) |
| 9 | Concept 2 Wallet + Analytics logo | ✅ Done (see Phase 9 notes) |
| 10 | Branded splash screen | ✅ Done (see Phase 10 notes) |
| 11–12 | Cross-platform testing, data-preservation verification | ✅ Done (see Phases 11–12 notes) |

## Phase 2 notes: Settings (2026-12-24)
- **Sections** (`ui/views/settings.py`): Settings now has a section switcher (`segmented_control`, key `settings_section`).
  Only the selected section renders.
  - **Customization:** the existing theme guidance. Real preferences arrive in Phase 3.
  - **Categories:** the existing add/remove, unchanged.
  - **Data & Privacy:** CSV backup, restore (CSV import), sample data, and the existing "Delete all" danger zone.
  - **About:** app name, version, runtime, developer, license.
- **Not shown yet:** Financial Preferences (Phase 3), Notifications (Phase 5), Storage Management (Phase 4).
  Showing them now would mean empty placeholder controls.
- **Safety:** loading sample data into a non-empty database now needs a confirmation checkbox. The danger zone recommends a backup first.
- **Version constant:** `config.APP_VERSION` (+ `APP_DEVELOPER`). A test keeps it equal to `pyproject.toml`, `desktop/package.json` and `mobile/package.json`.
- **No schema, identifier, storage-path or CI changes.**
- **Verification:** 105 tests pass (91 before), ruff clean. Checked visually at 1280 px and 390 px against a scratch database.
- **Not verified:** packaged Windows and Android builds (no builds run).

## Phase 3 notes: Customization (2026-12-24)
- **`preferences.py`:** a new root module, shipped through `APP_FILES`.
  - Stores a `Preferences` dataclass in `settings.json` beside the DB (follows `EXPENSE_DB_PATH`).
  - Writes atomically (temp file + `os.replace`).
  - Validates each field. A missing or corrupt file, or an invalid value, falls back to the default and never raises.
  - Reads are cached until the file's mtime changes.
- **Preferences:**
  - accent colour (6 options)
  - font size (14/16/18 px root)
  - compact mode
  - interface animations (reduced-motion is always honoured)
  - dashboard layout (Default/Compact)
  - date format (3 options)
  - number format (International default = v1.2 behaviour; Indian opt-in)
- **Where they apply:**
  - Accent: charts (`ui/charts.py`), KPI card top border, category chips.
  - Number format: `money()`, which covers every card, list and message.
  - Date format: transaction lists and dialogs, table date column, date inputs.
  - Compact dashboard: keeps all spec §7 core items (4 KPIs, monthly and category charts) and hides the daily chart and recent list.
- **Decisions (user, 2026-12-24):**
  - Theme stays on Streamlit's native ⋮ menu switcher, which is already persisted per device. Settings shows the current theme.
  - Accent applies to charts and app-owned elements only; built-in Streamlit widgets keep the theme blue.
- **Moved to other phases:**
  - "Remember sidebar state" → Phase 7 (needs the navigation rework).
  - Currency, budget cycle, financial year, default payment method → Financial Preferences.
- **Known limitations:**
  - `st.dataframe` amount columns and Plotly axis labels keep plain international grouping. Neither supports Indian grouping without turning numbers into text, which would break sorting.
  - The HTML report keeps its own formatting.
- **Tests isolated:** an autouse fixture in `tests/conftest.py` points every test at a temporary data folder, so no test can read or write the real `data/`.
- **Verification:**
  - 136 tests pass (105 before), ruff clean.
  - New tests cover persistence across a restart, corrupt files, invalid values, unsaved changes not being written, restore defaults, and the DB file being byte-identical after saving preferences.
  - Visually checked at 1280 px and 390 px with default and custom preferences. This caught and fixed a compact-mode bug that hid page titles on phones.
- **Not verified:** packaged builds. In particular, that Android IDBFS persists `settings.json` (see open questions).

## Phase 4 notes: Storage Management (2026-12-24)
- **`storage.py`** (new root module, shipped via `APP_FILES`):
  - Measures only files the app owns: the DB plus SQLite side files, `settings.json`,
    `backups/expenses-*.db`, and temp leftovers (`settings.json.tmp`, `backups/*.partial`).
    It never counts other files in the folder.
  - **Device disk space is shown only on the dev server.** Pyodide's virtual file system returns
    placeholder numbers, so on Windows and Android the UI says the figures cover app files only.
- **`database.py`** (still the only module that runs SQL):
  - `check_database_file()`: opens the file read-only (`mode=ro` URI), runs `integrity_check`, counts rows.
  - `Database.backup_to()`: SQLite online backup API, read-only source, refuses an existing target.
- **On-device backups** (Settings → Storage):
  - Creating one writes `.partial`, verifies integrity and that row counts match the live DB, then renames.
    It never overwrites: a name clash gets a `-N` suffix.
  - Users can download a backup (`.db`) or delete one, with a confirmation checkbox.
  - Only names matching `expenses-YYYYMMDD-HHMMSS[-N].db` inside `backups/` are accepted.
  - On Android, uninstalling removes on-device backups; the UI says so.
- **Clear temporary data:** deletes only the temp leftovers listed above. It never touches expenses,
  categories, preferences, backups or SQLite journals (tested by file hashes).
- **Verified in Pyodide** (bundled runtime, Python 3.14 / SQLite 3.39, in-memory FS): the read-only URI
  refuses writes, `integrity_check` works, `Connection.backup` copies all rows. NODEFS (Windows) and
  IDBFS (Android) are not verified.
- **Finding (pre-existing):** every app start runs `Database.initialize()`, whose `INSERT OR IGNORE`
  seeding changes the DB file's bytes (SQLite change counter) without changing any rows. It's harmless,
  but the DB can't be considered untouched just because the app was opened.
- **Not done:**
  - Restoring from a `.db` backup. It replaces the live DB, so it waits for the verified recovery work
    that also gates Reset (Phase 6).
  - Measuring or clearing Android's share cache. `download-bridge.js` writes shared files to the
    Capacitor CACHE dir, which Python can't see. That needs a JS bridge change and testing on a device;
    Android clears that cache itself when space is low.
- **Decision needed for Phase 5:** thresholds are percentages, but on Windows and Android there is no
  measured total to divide by. Options:
  - (a) Android: read the IndexedDB quota via `navigator.storage.estimate()` through a JS bridge.
    Windows: through Electron/Node. Both are native changes.
  - (b) A fixed app-data budget (e.g. 200 MB), explicitly labelled as an app limit, not device storage.
  - (c) Warnings on the dev server only.
- **Verification:** 160 tests pass (136 before), ruff clean. Checked visually at 1280 px and 390 px on a scratch DB.

## Phase 5 notes: Storage warnings (2026-12-24)
- **Budget (user decision, 2026-12-24):** a fixed 200 MB app-data budget (`config.STORAGE_BUDGET_BYTES`),
  always labelled as the app's budget, never as device storage.
  - Thresholds are configurable in `config.py`: warning ≥ 75 %, critical ≥ 90 %, recovery below 70 % (hysteresis).
  - Usage = everything `storage.report()` measures (DB, preferences and state, backups, temp files).
- **`storage_alerts.py`** (new, shipped via `APP_FILES`):
  - `classify()` and `next_state()` are pure functions.
  - `check()` measures, compares with the persisted state and reports `new_alert` / `show_banner`.
  - Alerts fire only when the level rises; never on refresh or restart at the same level.
  - De-escalation is silent; returning to normal resets the state.
  - A dismissed banner stays hidden until the level rises.
- **State:** stored in `app_state.json` beside the DB, separate from preferences. Atomic write, only on change.
  Corrupt or missing means normal. It's counted in storage figures, and its `.tmp` leftover is temporary data.
- **Where alerts appear:**
  - A toast on any page when the level rises (`app.py`, checked every rerun, which covers "after data additions").
  - A dismissible Dashboard banner with a "Manage storage" link.
  - A budget bar and level message in Settings → Storage.
  - A notification centre doesn't exist yet. Toasts are the in-app notification for now; a notification
    icon is listed in spec §2.1 for Phase 7.
- **Save failures:** `DatabaseError` is now caught on add expense, edit expense, add category and CSV import.
  - A storage-full error ("full", "no space", "disk I/O", "quota") gets a clear message; others get a generic one.
  - Forms keep the user's input (tested with a simulated "database or disk is full").
  - Saves are never blocked by the budget itself, only by real write failures.
- **Never deletes data:** the alerts only measure and inform.
- **Verification:** 192 tests pass (160 before), ruff clean.
  - Checked visually with a reduced budget (through a scratch wrapper script, no project change):
    critical banner plus one-time toast on desktop; banner without a repeat toast on a second session (phone).
- **Not verified:**
  - Packaged builds.
  - What the real storage-full error text looks like on NODEFS (Windows) and IDBFS (Android).
    IDBFS keeps files in memory and syncs to IndexedDB later, so a quota failure may surface at sync
    time, outside Python. If so, the app can't detect it.

## Backup recovery notes (2026-12-24)
- **Verification** (`database.check_database_file`, read-only):
  - integrity check, plus a **schema check**: exact column sets for `expenses` and `categories`,
    and `PRAGMA user_version` must not exceed `SCHEMA_VERSION = 0`, so files from a newer app are refused;
  - row counts;
  - a **fingerprint** (SHA-256 of every row of both tables, in id order).
  - Backups are now verified by fingerprint, not just row counts.
- **Restore** (`storage.restore_backup`):
  1. Verify the backup.
  2. Make a verified safety backup, `expenses-…-pre-restore.db`. If that fails, nothing is restored.
  3. Copy the backup in with SQLite's backup API (`Database.restore_from`), which is transactional.
  4. Check the result's fingerprint matches the backup exactly.
  - Any failure in steps 3–4 copies the safety backup back and verifies it. If even that fails,
    the error names the safety backup to restore by hand.
  - A restore can be undone by restoring its safety backup (tested).
- **Uploaded backups** (`storage.add_backup_file`): a `.db` file is accepted only with the SQLite
  header and a passing check. It's stored as `expenses-…-uploaded.db` and never changes current data;
  restoring it is a separate step. This is the recovery path after an Android reinstall.
- **UI** (Settings → Storage → Backups):
  - The selected backup shows its contents (expense and category counts) or why it can't be restored.
  - "Restore this backup" needs typing `RESTORE` plus the button. Delete is in its own expander.
  - "Add a backup file" uploads a `.db` file.
- **Tests:** 18 new; 210 tests pass, ruff clean. They cover:
  - exact row-for-row restore and undo;
  - invalid, foreign and newer-version files refused with no change;
  - no restore without a safety backup;
  - rollback after a failed copy and after failed verification (simulated);
  - bad uploads leave nothing behind;
  - typed confirmation in the UI.
- **Verified in Pyodide** (bundled runtime, the project's own modules, `/home/pyodide/data`):
  40-row backup → delete to 5 → restore → 40 rows, fingerprint match; safety backup holds the 5-row state.
  Same limits as before: in-memory FS, so real Windows (NODEFS) and Android (IDBFS) storage is not verified.
- **Not done:** `.db` upload/download haven't been tried on a real Android device (file picker, share sheet).

## Phase 6 notes: Reset Application (2026-12-24)
- **Scope** (from the current schema):

  | Data | On reset |
  |---|---|
  | `expenses` | Deleted, one transaction |
  | `categories` (incl. custom) | Kept |
  | `settings.json` | Kept |
  | `app_state.json` | Kept |
  | backups | Kept |

  There are no accounts or credentials. Dashboard figures, charts and reports are computed from
  `expenses`, so they reset automatically.
- **`storage.reset_financial_data`:**
  1. Make a verified safety backup (`…-pre-reset.db`). If that fails, nothing is deleted.
  2. `delete_all_expenses()` (one SQLite transaction).
  3. Check zero expenses remain and the category count is unchanged.
  - If step 2 or 3 fails, the safety backup is copied back and verified (the shared `_roll_back`).
  - Undo = restore the pre-reset backup (tested).
- **UI** (Settings → Data & Privacy → Reset application):
  - Explains exactly what's deleted (count, total, date range) and what's kept, and recommends a backup.
  - Needs `DELETE ALL DATA` typed exactly, then a final confirmation dialog (Cancel or "Delete N expenses").
  - Runs only from that button; never automatically.
  - It **replaces** the old "Danger zone → Delete all expenses", which had only a `DELETE` prompt
    and no safety backup.
- **Tests:** 12 new; 222 tests pass, ruff clean. They cover:
  - the exact phrase, including wrong case and partial phrases;
  - disabled with no data;
  - nothing deleted before the final click; Cancel deletes nothing;
  - everything outside scope is kept;
  - no reset without a safety backup;
  - rollback after a silent no-op delete and after a partial delete;
  - undo.
- **Visual check** at 390 px (explanation and dialog), on a scratch DB.

## Phase 7 notes: Desktop navigation (2026-12-24)
- **Sidebar** (`app.py`, Streamlit's native collapsible sidebar), with spec §2.1 groups:
  - Dashboard, Transactions, Analytics, Reports
  - **Financial management:** Categories
  - **Preferences:** Settings
- **Left out:** Budgets, Recurring Expenses, Savings Goals and Payment Methods (deferred until
  migrations), and User Profile and Logout (excluded). Navigation items must lead somewhere real.
- **Add Expense:** the page is registered with `visibility="hidden"`, so it's not in the sidebar.
  It's reached through a primary **Add expense** button at the top right of every other page
  (`_header_actions` in `app.py`).
  - On screens wider than 640 px the button sits on the title line (CSS on `.st-key-header_actions`).
  - Phase 8 moved it into the header bar at all widths.
- **New Categories page** (`ui/views/categories.py`):
  - The add/remove card is shared with Settings → Categories (`categories_card`).
  - A read-only usage list shows expenses and total per category, including unused ones.
- **Sidebar state** (deferred from Phase 3): Streamlit doesn't tell Python when the user collapses
  the sidebar, so it can't be tracked automatically. Instead a saved preference, "Sidebar when the
  app opens" (Automatic / Expanded / Collapsed), feeds `st.set_page_config(initial_sidebar_state=...)`.
- **Not done:**
  - Notification icon: there is no notification centre; toasts are used.
  - Profile/avatar menu: no accounts.
  - Logo-click toggles the sidebar: spec says "may"; Streamlit's logo is a link, not a toggle.
- **Tests:** 9 new; 231 tests pass, ruff clean. They cover:
  - the page registry (only real destinations; Add hidden);
  - the header action opens the form and is hidden there;
  - the Categories page usage and adding a category;
  - the sidebar preference is saved and applied at startup.
- **Visual check:** 1280 px (Dashboard, Categories, Add expense, Transactions) and 390 px.

## Phase 8 notes: Mobile navigation (2026-12-24)
- **Bug fix, theme switcher (pre-existing since v1.2):** `.streamlit/config.toml` had
  `toolbarMode = "minimal"`, which hides Streamlit's ⋮ menu entirely, so the Light/Dark/System
  switcher that Phase 3 relied on was unreachable. It's now `"viewer"`. The menu also offers
  Streamlit's own Print and Record screen items. A test pins the setting (`test_build_web.py`).
  The desktop and Android builds read this same file (`scripts/build_web.py`).
- **Layout switch:** CSS only, by viewport width (≤ 640 px = phone layout, in `ui/styles.py`).
  Android tablets therefore get the desktop layout, and a very narrow Windows window gets the
  phone layout. There's no runtime check, so both builds behave the same.
- **Top bar (phones):** logo, then **+ Add** (the `header_add` button, label shortened by CSS) and
  the ⋮ menu. The header Add button is fixed in Streamlit's header bar at all widths and sits on
  the header's layer (z-index 999990), so the open drawer covers it.
- **Logo opens the drawer:** Streamlit's expand-sidebar button is stretched over the logo, and the
  logo link ignores taps (`pointer-events: none`), so tapping the logo opens the sidebar as a
  slide-in drawer with the full grouped navigation.
- **Drawer closes after a choice:** Streamlit leaves the sidebar open after navigating on phones.
  A small fixed script (`_DRAWER_SCRIPT`, via `st.html(..., unsafe_allow_javascript=True)`) clicks
  Streamlit's collapse button after a drawer link is tapped, at ≤ 640 px only. It contains no user
  data. If Streamlit renames that button, the drawer just stays open (no error).
- **Bottom nav (phones):** Dashboard, Transactions, Analytics, Settings (`_bottom_nav` in `app.py`,
  native `st.page_link`s in a keyed container). The current page's wrapper is keyed `bn_on_<page>`
  and is highlighted with the accent colour. Page content gets bottom padding so the bar never
  covers it; the bar respects the Android safe-area inset.
- **Fragile points:** the CSS relies on Streamlit test ids (`stHeader`, `stExpandSidebarButton`,
  `stHeaderLogoContainer`, `stMainMenu`, `stSidebarCollapseButton`, `stPageLink-NavLink`).
  Recheck the phone layout after any Streamlit upgrade.
- **Tests:** 4 new; 235 pass, ruff clean. They cover the toolbar mode, the bottom nav's four
  destinations and the current-page marker (including on the hidden Add page), and the drawer
  script being phone-only.
- **Visual and interaction check** (Edge with touch emulation, scratch DB) at 390 and 360 px:
  logo tap opens the drawer; tapping Categories navigates and closes it; bottom nav reaches
  Analytics; + Add opens the form. Desktop 1280 px unchanged apart from the header-bar button.
- **Not verified:** the packaged Android app (WebView) and the Windows app. No builds were run.

## Phase 9 notes: Concept 2 logo (2026-12-24)
- **Artwork:** an SVG drawn from the spec §5 description and approved by the owner on 2026-12-24.
  Purple-to-blue gradient wallet (`#7c3aed` → `#2563eb`), a lighter card behind it, a clasp tab,
  a white pie chart with one slice pulled out and three rising white bars.
- **Sources in `assets/`:**
  - `logo.svg`: wallet plus "Smart Expense" wordmark (purple-to-blue text), for light theme.
  - `logo-dark.svg`: same artwork with a lighter wordmark (`#a78bfa` → `#60a5fa`), for dark theme
    (owner's request).
  - `logo-mark.svg`: wallet only; used as the page/tab icon (`page_icon`).
  - `icon.svg` (rounded white tile) and `icon-full.svg` (full-bleed white, wallet inside the
    centre safe zone): sources for the PNG icons. Not shipped in the app.
- **Where it's used:** sidebar, phone top bar and drawer (`st.logo` in `app.py`, chosen by
  `logo_path()` from `st.context.theme.type`); tab icon; regenerated PNGs, same sizes and paths:
  `desktop/resources/icon.png` (Windows app and installer icon), `mobile/assets/icon-only.png`
  (Android icon source), `web/icons/*` (favicon, PWA icons, maskable, Apple touch).
- **Rendering the PNGs:** done with the installed Edge through Playwright from the SVG sources
  (no new packages). The script isn't in the repo because Playwright isn't a project dependency;
  redraw from `assets/icon*.svg` at the sizes listed in `tests/test_branding.py`.
- **Android icon:** CI runs `capacitor-assets generate` with `--iconBackgroundColor '#2f84e6'`
  (unchanged, per the CI rule). `icon-only.png` is now opaque white and full-bleed so it should
  cover that background. **Unverified until the next approved Android build**: if the launcher
  icon shows a blue ring, changing that flag to `#ffffff` needs a separate CI review.
- **Known limitation:** switching theme in the ⋮ menu doesn't rerun the app, so the wordmark
  updates at the next interaction (any click or page change), not instantly.
- **Not changed:** the Android splash images (`mobile/assets/splash*.png`) and the loading
  screen still show the old branding; they belong to Phase 10.
- **Tests:** `tests/test_branding.py` (18): SVGs well-formed, self-contained and in the Concept 2
  palette; dark wordmark differs only in text colour; logos are shipped (`APP_FILES`); icon PNGs
  keep their sizes; light/unknown theme → `logo.svg`, dark → `logo-dark.svg`. 253 pass, ruff clean.
- **Visual check** (Edge, scratch DB): desktop light and dark, phone dark (wordmark in top bar),
  live theme switch, preview sheet of all sizes (16–512 px); phone drawer flow rechecked at
  390 and 360 px.

## Phase 10 notes: Startup splash (2026-12-24)
- **One splash for both apps:** `web/splash.html` (styles, markup, script). Dark navy background
  with purple/blue/cyan glows, the Concept 2 mark (inline SVG, same shapes as
  `assets/logo-mark.svg`, checked by a test), "Smart Expense", "Take control of your money.",
  and an animated gradient progress bar with a plain-language stage label.
- **Animation:** logo scale-in/fade-in with a soft glow; the logo's three bars grow in turn (the
  small chart-drawing motion); name, then tagline, fade in; fade-out into the dashboard. CSS
  only. `prefers-reduced-motion` turns every animation and transition off.
- **Real progress only:** the bar moves only on the runtime's own startup events
  (`loadProgress` messages mapped to 4 stages: app engine, files, charts and reports, starting
  the app; then `loadFinished` = "Opening your dashboard"). Unknown messages don't move it. No
  timers drive progress. The technical messages go to the developer console (`[startup] …`).
- **Hides when the page is really drawn:** Streamlit's skeleton (`stAppSkeleton`) gone, and the
  page title (`h1`) or an app message (`stAlert`/`stException`, e.g. a database error) visible,
  and, when events are connected, `loadFinished` received.
  - **Bug fixed:** the v1.2 splash hid on Streamlit's first empty placeholder (~0.4 s), which
    exposed the grey skeleton for the rest of startup.
- **Errors:** `loadError` shows "Smart Expense couldn't start", technical details (collapsed)
  and **Try again** (reload). After 90 s without the page, a "taking longer than usual" note
  with **Restart** appears; startup keeps going.
- **Android/web** (`web/index.html`, filled by `render_index`): `mount()`'s kernel events
  (`_kernel`, which stlite marks unstable; guarded, so without it the splash still hides when
  the page appears). stlite's progress toasts are off (`disableProgressToasts`); error toasts
  stay. The Android page has no extra hint; the web page keeps its first-download note.
- **Windows** (`scripts/brand_desktop.py`): `npm run dump` now runs it right after
  `dump-stlite-desktop-artifacts` (`desktop/package.json` → `scripts.dump`). It inserts the
  same splash into the generated `desktop/build/index.html`, sets the window title to
  "Smart Expense Tracker" (was "Stlite Desktop" until Streamlit set it), forwards the Node.js
  worker's events from `window.nodeJsWorkerAPI`, and hides stlite's non-error toasts.
  Idempotent; fails loudly if stlite's page changes shape. CI already runs `npm run dump` with
  Python set up, so `release.yml` is unchanged.
- **Android launch screen:** `mobile/assets/splash.png` and `splash-dark.png` redrawn: navy
  `#0b1024` with the new mark (same 2732 px RGB format), so the native screen leads into the
  web splash. CI's `--splashBackgroundColor` flags (`#f7f8fa` / `#121417`) are unchanged; on
  Android 12+ the system launch screen may use that colour with the app icon instead.
  Unverified until the next approved Android build.
- **Verified:**
  - Android page built into the scratchpad (`build_mobile.build(out)`), served locally, real
    Pyodide startup in Edge: stages advanced 17 → 33 → 50 → 67 → 100 %, splash left only when
    the dashboard title was visible (~10–13 s), no toasts; 390 px with reduced motion; a
    forced failure (missing runtime file) showed the error state and Try again reloaded.
  - Windows: Node.js isn't installed on this PC, so `npm run dump`/electron-builder couldn't
    run. Instead the script branded the existing generated page and the real Electron runtime
    (`desktop/node_modules/electron`) was driven with `--user-data-dir` in the scratchpad
    (first confirmed with a throwaway script that this moves `userData`). All five stages,
    dashboard hand-off, title, no toasts. The real `%APPDATA%\Smart Expense Tracker\data\
    expenses.db` was unchanged (size and timestamp) and the test data went to the scratchpad.
    That page held older (v1.2) app files from the last dump; a fresh dump refreshes them.
- **Tests:** `tests/test_splash.py` (13) and 2 more in `tests/test_branding.py`. 268 pass, ruff clean.

## Phases 11–12 notes: testing and data preservation (2026-12-24)
- **v1.2 fixture:** `tests/fixtures/v1_2_0_expenses.db`, made by the v1.2.0 code itself
  (`git archive main`): 112 expenses (sample data, custom "Pets" category, Unicode notes, a
  0.01 amount), 9 categories, `user_version` 0. Tests only ever copy it.
- **`tests/test_upgrade.py` (9):** every V2 page and Settings section, and the whole app, open
  the v1.2 database without changing a row (fingerprint); storage figures; backup → restore
  round trip; reset keeps categories and `settings.json` and its safety backup undoes it;
  preferences stay outside the database; categories used by v1.2 expenses can't be removed.
- **Windows smoke test (`tests/e2e/smoke_desktop.py`), rewritten for V2:** starts the packaged
  app on a copy of the v1.2 database in a temporary `--user-data-dir`; checks the splash hands
  over with no startup toasts and the window title; v1.2 data shown (112); adds an expense
  from the header button; visits every page and Settings section; saves preferences; creates
  a backup; restarts; checks everything persisted; runs Reset Application (typed phrase +
  final confirmation) and restores the pre-reset backup; finally compares every v1.2 row with
  the fixture. No internet requests allowed. The CI workflow already runs this file, so
  `release.yml` is unchanged.
  - **Local run (real Electron runtime, V2 app files copied into the generated build):
    PASSED.** This is the first check of backups, restore and reset on real Windows storage
    (NODEFS). The real `%APPDATA%` database was unchanged.
- **Bug found and fixed:** the Windows window opens 711 CSS px wide on this PC (125 %
  scaling); from 641 to 768 px Streamlit overlays the sidebar, which stayed open after
  navigating. The auto-close script now closes the sidebar whenever it overlays the page
  (measured at click time), not only at ≤ 640 px.
- **CI run 51633948189** (release workflow, `workflow_dispatch` on `feature/v2-upgrade` at
  6858faf; nothing published: the publish job only runs for `v*` tags):
  - Lint + 276 unit tests: passed.
  - **Windows:** fresh `npm run dump` ran `brand_desktop.py` ("Added the startup splash");
    packaged `.exe` smoke test **PASSED** (every step above, ready in ~17 s, v1.2 records
    identical, no internet).
  - **Android:** APK built (debug-signed: no release key, as known); emulator (API 35) showed
    the V2 dashboard with the top bar and bottom navigation after 75 s; no errors in logcat.
  - Linux passed. macOS (out of scope, kept per the CI rule) never got a runner (GitHub macOS
    capacity) and was cancelled after 15 min with no steps run, so the run as a whole is
    marked failed. The publish job was skipped; v1.2.0 is still the latest release.
  - All build artifacts were deleted from the run after review (public repository; the
    debug-signed V2 APK must not stay downloadable).
- **Android page in a phone-sized browser** (Edge, 390 px, touch, IndexedDB storage like
  the Android WebView; scratch build of `build_mobile`): **PASSED**. Bottom nav (4 items);
  "Add a backup file" with the v1.2 database, then restore (112); + Add (113); save a
  preference; reopen the app: 113 expenses and the preference kept (**`settings.json`
  persists on IndexedDB**, answering the open question in the browser; still to confirm on a
  device); reset and restore the pre-reset backup (113); logo opens the drawer, Categories
  (shows v1.2 "Pets") opens and the drawer closes; no exceptions.

### Acceptance checklist (spec §10)
| Item | Status |
|---|---|
| Windows / Android supported | ✅ Both built and smoke-tested in CI |
| iOS, macOS, Linux, web out of scope | ⚠️ macOS and Linux app builds removed from `release.yml` and `desktop/package.json` (2.0.0); the web app (`pages.yml`) still exists, removal needs a separate review |
| Collapsible desktop sidebar; top-right Add | ✅ |
| Mobile logo drawer, top-right Add, 4-item bottom nav | ✅ |
| Drawer: financial sections and account actions | ⚠️ Only real destinations; Budgets etc. deferred, Profile/Logout excluded |
| No Help / Support / Feedback | ✅ |
| Settings grouped; customization works and persists | ✅ |
| Financial Preferences separate from customization | ⏸ Deferred (currency, budget cycle, payment method) |
| Category management safe with existing references | ✅ In-use and default categories can't be removed |
| Export, backup and restore | ✅ CSV export, verified backups, restore (Windows disk, IndexedDB) |
| Reset: typed + final confirmation; keeps preferences | ✅ |
| Storage figures measured; thresholds; locations; no duplicates; recovery; cleanup; save failures | ✅ Unit and UI tests; not driven to 75 % in a packaged app |
| Concept 2 logo used consistently | ✅ App, icons, splash (Android launcher icon look unverified on device) |
| No technical startup text; splash follows real init; retry; reduced motion; dashboard only when ready | ✅ |

### Still open (needs a device or an owner decision)
- **Real Android device:** IndexedDB persistence across a full app restart, launcher icon and
  Android 12+ launch screen look, file picker and share sheet for backups.
- **Android updates:** v1.2.0 installs can't update in place (debug key). The release key and
  the v1.2 users' backup-and-reinstall notice are still required before any V2 Android release.
- **Storage warnings in a packaged app** at real 75 %/90 % levels (only lowered-budget checks).

## Current constraints
- Supported targets: Windows and Android only. CI and other build configs stay untouched pending review.
- Frozen: app identifiers, signing setup, data dir `/home/pyodide/data`, `expenses.db`, existing records.
- No DB schema changes until versioned migrations with automatic backup exist.
- Preferences go in `settings.json` beside the DB, never in SQLite.
- No V2 Android release: the v1.2.0 APK is debug-signed with an unrecoverable key (see audit §4).

## Deferred features
| Feature | Blocked by |
|---|---|
| Budgets, Recurring Expenses, Savings Goals | Versioned migrations |
| Persistent custom Payment Methods | Versioned migrations |
| Category rename, icons, new category persistence (existing add/remove stays) | Versioned migrations |
| Native Android notifications | Deferred; in-app notifications first |
| User Profile, Logout | Excluded: no authentication |
| Help, Support, Feedback | Excluded by spec |
| Android V2 release | Real-device test; then tag `v2.0.0` (key, CI enforcement and migration notice are done) |

## Prerequisite work (not yet scheduled)
- [ ] Versioned migrations (`PRAGMA user_version`, `VACUUM INTO` pre-migration backup)
- [x] Complete backup: `.db` backups include everything (unused custom categories, IDs, timestamps); restore round trip verified
- [ ] CSV backup still omits unused custom categories (the `.db` backup covers them)
- [x] Android release keystore and secrets (2026-12-26). Key created on the owner's PC in
  `%USERPROFILE%\Documents\SmartExpenseTracker-signing` (never in the repo): PKCS12, alias
  `release`, RSA 4096, valid to 2054-05-13, `CN=Smart Expense Tracker, O=Smart Expense Tracker`,
  SHA-256 `56:06:B5:40:D1:5F:DC:E5:F7:32:C8:CC:F9:19:2C:37:C0:64:CB:ED:09:2E:57:8F:7C:91:E2:CA:98:DA:AE:7C`.
  Repository secrets `ANDROID_KEYSTORE_BASE64` and `ANDROID_KEYSTORE_PASSWORD` set. The owner
  must keep two backups of the key and password: losing them repeats the 1.2.0 problem.
- [x] `release.yml` fails a `v*` tag build when the key is missing (owner-approved); manual runs
  can still debug-sign. Pinned by `tests/test_release_signing.py`.

## Open questions to verify during implementation
- Android: does stlite persist IDBFS writes to `settings.json` without an explicit sync? **Yes in a browser** (Phases 11–12: kept after reopening the app); still to confirm in the Android WebView after a full restart.
- Windows: does the Portable `.exe` use the same `%APPDATA%` folder as the installed app? (Assumed.)
