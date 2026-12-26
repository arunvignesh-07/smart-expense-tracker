# CLAUDE.md

Permanent instructions for AI agents working on Smart Expense Tracker.

- **Requirements:** [docs/PRODUCT_SPEC.md](docs/PRODUCT_SPEC.md) is the source of truth.
  The decisions below override it where they differ.
- **Verified architecture and data facts:** [docs/V2_AUDIT.md](docs/V2_AUDIT.md)
- **Progress, deferred features:** [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md).
  Update it after each completed phase.

## Platforms
Windows (Electron + `@stlite/desktop`) and Android (Capacitor + `@stlite/browser`) only.
Python runs on **Pyodide (WebAssembly)** in both. The local server (`streamlit run app.py`)
is for development and tests. The macOS and Linux app builds were removed in 2.0.0; don't
re-add them. Leave CI (`ci.yml`) and the web build (`pages.yml`) untouched; removing the web
build needs a separate review.

## Architecture (extend it, don't rebuild it)
- Python 3.11+, Streamlit 1.68, SQLite, Pandas, Plotly.
- Layers: `app.py` + `ui/` → `expense.py` / `analytics.py` / `report.py` / `importer.py`
  → `database.py` (the only module that runs SQL) → SQLite.
- Pages: `ui/views/<page>.py` with `render()`, registered in `ui/navigation.py`, grouped in `app.py`.
- Runtime: `config.RUNTIME` (`server` | `desktop` | `android` | `web`). Keep platform code
  behind it and document the differences.
- Startup splash: `web/splash.html`, shared by the Android/web page and the Windows page
  (added after `npm run dump` by `scripts/brand_desktop.py`).
- Shipped files: `scripts/build_web.py::APP_FILES`. `ui/**/*.py` is automatic; add new root
  modules and assets by hand.
- Pyodide limits: no threads, subprocesses, native extensions, network calls or heavy new dependencies.

## Data safety (non-negotiable)
Never change these identifiers:

| Identifier | Value | Location |
|---|---|---|
| Android `appId` | `io.github.arunvignesh07.smartexpensetracker` | `mobile/capacitor.config.json` |
| Android `androidScheme` | `https` | `mobile/capacitor.config.json` |
| Electron `name` / `productName` | `smart-expense-tracker` / `Smart Expense Tracker` | `desktop/package.json` |
| Electron `build.appId` | `io.github.arunvignesh07.smartexpensetracker` | `desktop/package.json` |
| Data dir / DB file | `/home/pyodide/data/expenses.db` | `config.py`, `desktop/package.json`, `scripts/build_mobile.py` |
| Dev DB | `data/expenses.db` | `config.DEFAULT_DB_PATH` |

- **Schema:** no changes to `database.SCHEMA` until versioned migrations exist. Migrations need
  `PRAGMA user_version`, an automatic `VACUUM INTO` backup before migrating, and additive,
  transactional steps.
- **Real data:** never delete, overwrite, move or write to a real database or its records.
  Tests use `tmp_path` only.
- **Destructive actions:** typed confirmation plus a final confirmation, one transaction, never automatic.
  Anything that replaces or deletes financial data first takes a verified safety backup
  (`storage.create_backup`) and rolls back on failure, as `storage.restore_backup` does.
- **Signing and releases:** don't change Android signing (`release.yml`). Don't tag, publish or
  distribute builds (Android V2 especially) without explicit approval.
- **Builds:** don't run packaging builds (`npm`, `stage_desktop.py`, electron-builder, Gradle) unless asked.

## Product decisions
- **Preferences:** store them in `settings.json` in the same data dir as the DB
  (`/home/pyodide/data/` on devices, `data/` on the dev server). Never in SQLite. Tolerate a
  missing or corrupt file by falling back to defaults.
- **Deferred until migrations exist:** Budgets, Recurring Expenses, Savings Goals, persistent
  custom Payment Methods, and new category features (rename, icons, new persistence). The
  existing category add/remove stays as is.
- **Excluded:** User Profile and Logout (no authentication). Help, Support and Feedback (spec).
- **Theme:** Streamlit's native ⋮ menu switcher (no Python API to set it; needs
  `toolbarMode = "viewer"` in `.streamlit/config.toml`). Accent colour applies
  to charts and app-owned elements only, never via CSS overrides of built-in widgets.
- **Notifications:** in-app only (including storage warnings). Native Android notifications are deferred.
- **Logo:** only the approved Concept 2, Wallet + Analytics (purple-to-blue gradient wallet,
  pie chart, rising bars). Never substitute another concept.
- **Reset Application:** only after backup and recovery are implemented and verified. It deletes
  financial records only; it keeps `settings.json` and other app preferences.

## Workflow
- One spec phase (§9) at a time. Before each phase, check it against these rules and raise
  any conflict before writing code.
- Every change ships with tests (`tests/test_app.py` uses `AppTest`):
  `pytest`, `ruff check .`, `ruff format .` (line length 100).
- Record user-facing changes under `## [Unreleased]` in `CHANGELOG.md`.
- Commit only when asked.
