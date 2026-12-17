# 💸 Smart Expense Tracker

[![CI](https://github.com/arunvignesh-07/smart-expense-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/arunvignesh-07/smart-expense-tracker/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.68-FF4B4B?logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-D7FF64?logo=ruff&logoColor=black)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/arunvignesh-07/smart-expense-tracker?label=download)](https://github.com/arunvignesh-07/smart-expense-tracker/releases/latest)
[![Deploy web app](https://github.com/arunvignesh-07/smart-expense-tracker/actions/workflows/pages.yml/badge.svg)](https://github.com/arunvignesh-07/smart-expense-tracker/actions/workflows/pages.yml)

A personal-finance app for recording, managing, analysing and visualising
your expenses. It is built with **Python**, **Streamlit**, **SQLite**,
**Pandas** and **Plotly**. Download it for **Windows, macOS, Linux or
Android**, or use it in the browser on any device (including iPhone). It works
**fully offline**, keeps your data on your device, and has light and dark themes.

## ⬇️ Download

### [Download the latest version →](https://github.com/arunvignesh-07/smart-expense-tracker/releases/latest)

Ready-made apps that work **completely offline**: no Python, no account, no
internet. Open the release page and pick the file for your device under **Assets**:

| Device | File |
|---|---|
| **Windows 10/11** | `…-Windows-Setup.exe` (installer) or `…-Windows-Portable.exe` (no install) |
| **Mac** | `…-macOS-arm64.dmg` (Apple Silicon, M1 or newer) or `…-macOS-x64.dmg` (Intel) |
| **Linux** | `…-Linux-x64.AppImage` |
| **Android 8+** | `…-Android.apk` |
| **iPhone / iPad** | Use the web app below (*Add to Home Screen*). Apple only allows installing apps through the App Store. |

The apps are not signed with a paid certificate, so the first time you open
one your system asks you to confirm. On **Windows**, click *More info → Run
anyway*. On **macOS**, go to *System Settings → Privacy & Security → Open
Anyway*. On **Android**, allow *Install unknown apps*. The release notes
explain each step.

### 📲 Or use the web app: [open it in your browser →](https://arunvignesh-07.github.io/smart-expense-tracker/)

You can also **install the web app** on any device. It runs entirely in your
browser, and **your data stays on your device**.

| Device | How to install |
|---|---|
| **Windows / Mac / Linux** (Chrome or Edge) | Open the link → click the **Install** icon (⊕) in the address bar, or **⋮ menu → Apps → Install Smart Expense Tracker**. It gets its own window and Start-menu / Dock icon. |
| **Android** (Chrome) | Open the link → **⋮ menu → Add to Home screen → Install**. |
| **iPhone / iPad** (Safari) | Open the link → **Share** button → **Add to Home Screen**. |

The first launch downloads the app (about 30 MB) and takes up to a minute.
After that it starts in a few seconds and **works offline**.

> **Your data, your device.** Expenses are saved in the browser's private storage
> on each device. They are never uploaded, and they are not shared between
> devices. To move data (for example, phone → laptop), use
> **Settings → Download backup (CSV)** on one device and **Settings → Import from CSV**
> on the other. Importing skips expenses that are already there. Clearing the
> site's browser data erases its expenses, so keep a backup.

![Dashboard on desktop](assets/screenshots/dashboard-desktop-light.png)

---

## ✨ Features

| Area | What you can do |
|---|---|
| **Dashboard** | Total spent, current month (with % change vs last month), average daily spend, top category, monthly bar chart, category breakdown, 30-day daily chart with a 7-day average, recent transactions |
| **Expense management** | Add, view, edit and delete expenses with amount, category, date, payment method, description and notes. Edits and deletes happen in a dialog, and deleting asks for confirmation. |
| **Categories** | 8 default categories (Food, Transportation, Education, Shopping, Entertainment, Healthcare, Bills, Others) plus your own custom categories. A category that is still in use can't be deleted. |
| **Search & filter** | Search descriptions and notes; filter by category, payment method and date range (presets or a custom range); sort by date or amount |
| **Analytics** | Spending by category and payment method, monthly trends, daily spending, average spend per weekday, highest and lowest expenses, and a side-by-side comparison of any two months |
| **Reports** | Monthly summary, downloadable HTML report (print it or save it as PDF), category summary CSV, monthly or full transaction CSV export |
| **Backup & import** | One-tap CSV backup; import a backup or any CSV with Date, Description, Category and Amount columns. Rows are validated and duplicates skipped; missing categories are created. |
| **Apps for every device** | Downloadable offline apps for Windows (`.exe`), macOS (`.dmg`), Linux (`.AppImage`) and Android (`.apk`), plus an installable web app for iPhone and any browser. |
| **Validation** | Rejects zero, negative, non-numeric and extreme amounts, future dates, unknown categories and payment methods, and over-long text. All problems are reported at once. |
| **Themes** | Light and dark themes (⋮ menu → Settings → Choose app theme), or follow your device's setting |
| **Responsive** | Layout adapts from 4-column desktop to stacked mobile. Navigation collapses into a menu on small screens, and buttons are touch-friendly. |

## 📸 Screenshots

> All screenshots use generated **sample data**, not real financial information.

| Laptop · dark theme | Tablet · analytics |
|---|---|
| ![Dashboard dark](assets/screenshots/dashboard-laptop-dark.png) | ![Analytics tablet](assets/screenshots/analytics-tablet.png) |

| Phone · dashboard | Phone · transactions (dark) | Phone · edit dialog |
|---|---|---|
| ![Phone dashboard](assets/screenshots/dashboard-phone.png) | ![Phone transactions](assets/screenshots/transactions-phone-dark.png) | ![Edit dialog](assets/screenshots/edit-dialog-phone.png) |

<details>
<summary>Reports page (desktop)</summary>

![Reports](assets/screenshots/reports-desktop.png)
</details>

## 🧰 Technology stack

| Technology | Why it is used |
|---|---|
| **Python 3.11+** | Application and business logic |
| **Streamlit** | Builds the interactive web UI in pure Python, with no HTML/JS framework needed |
| **SQLite** (`sqlite3`, built into Python) | Persistent storage in a single local file, with no database server to install |
| **Pandas** | Grouping, resampling and aggregation for analytics |
| **Plotly** | Interactive charts with hover tooltips that resize with the screen |
| **stlite** (Streamlit + Pyodide/WebAssembly) | Runs the same Python app inside the browser for the installable version, with no server |
| **Pytest** | Automated tests for the database, business rules, analytics, reports and UI |

## 🏗️ Architecture

The app is split into layers. Each layer only talks to the one below it:

```
┌──────────────────────────────┐
│  app.py  +  ui/              │  Streamlit pages, charts, CSS   (presentation)
├──────────────────────────────┤
│  expense.py   analytics.py   │  validation & business rules,   (logic)
│  report.py                   │  pandas calculations, reports
├──────────────────────────────┤
│  database.py                 │  the ONLY module that writes SQL (data access)
├──────────────────────────────┤
│  data/expenses.db  (SQLite)  │                                  (storage)
└──────────────────────────────┘
```

```
FirstProject/
├── app.py                 # Entry point: page config + navigation
├── config.py              # Constants: categories, payment methods, currency, DB path
├── database.py            # SQLite schema + CRUD with parameterised queries
├── expense.py             # Expense model, validation, ExpenseManager service
├── analytics.py           # Pure pandas analytics functions
├── report.py              # HTML / CSV report generation
├── importer.py            # CSV import with validation and duplicate detection
├── sample_data.py         # Generates fake demo data
├── ui/
│   ├── components.py      # Reusable widgets: KPI cards, forms, filters, formatting
│   ├── charts.py          # Plotly figure builders
│   ├── styles.py          # Custom responsive CSS
│   ├── navigation.py      # Page registry
│   └── views/             # One module per page
│       ├── dashboard.py  add_expense.py  transactions.py
│       └── analytics_view.py  reports.py  settings.py
├── web/                   # Installable-app shell: page, manifest, service worker, icons
├── desktop/               # Windows / macOS / Linux app (Electron + stlite desktop)
├── mobile/                # Android app (Capacitor), icons, download bridge
├── scripts/
│   ├── build_web.py       # Builds the browser version into site/
│   ├── stage_desktop.py   # Copies the app into desktop/ before packaging
│   └── build_mobile.py    # Builds the fully offline bundle for Android
├── tests/                 # Pytest suite (uses temporary databases)
│   └── e2e/               # Smoke test that drives the packaged desktop app
├── assets/                # Logo and README screenshots
├── data/                  # Your local database lives here (git-ignored)
├── .streamlit/config.toml # Light/dark theme configuration
├── .github/               # CI + Pages deploy workflows, issue & PR templates
├── requirements.txt       # Runtime + test dependencies
├── requirements-dev.txt   # Adds development tools (Ruff)
└── pyproject.toml         # Project metadata + pytest settings
```

### Three ways to run the same code

| | Downloaded apps | Web app | Local server |
|---|---|---|---|
| Runs on | Windows, macOS, Linux (Electron) and Android (Capacitor) | Any modern browser | Your computer (`streamlit run app.py`) |
| How Python runs | Bundled WebAssembly Python (**Pyodide** via **stlite**) | Same, downloaded on first visit | Regular Python |
| Internet needed | Never | First visit only | No |
| Data stored in | A SQLite file in the app's private folder | Browser storage (IndexedDB) | `data/expenses.db` |
| Built by | `release.yml` on every version tag | `pages.yml` on every push | – |

The downloaded apps bundle everything the app needs: the Python runtime,
pandas, Plotly and Streamlit. That is why they work with no internet at all.

`scripts/build_web.py` copies the app's Python files into `site/`, together with
a page that boots stlite, a web-app manifest and a service worker for
offline use. The code detects where it runs (`config.RUNTIME`) only to adjust the
wording in Settings. Everything else is identical.

### Database schema

```sql
CREATE TABLE expenses (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    amount          REAL    NOT NULL CHECK (amount > 0),
    category        TEXT    NOT NULL,
    description     TEXT    NOT NULL,
    notes           TEXT    NOT NULL DEFAULT '',
    expense_date    TEXT    NOT NULL,          -- ISO date: YYYY-MM-DD
    payment_method  TEXT    NOT NULL,
    created_at      TEXT    NOT NULL,          -- ISO timestamp
    updated_at      TEXT    NOT NULL
);

CREATE TABLE categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    is_default  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL
);
```

Every query uses `?` placeholders, so user input is never mixed into SQL text.
This protects against SQL injection, and a test checks it.

## 🚀 Installation

**Prerequisites:** Python 3.11 or newer, and Git.

```bash
# 1. Clone the repository
git clone https://github.com/arunvignesh-07/smart-expense-tracker.git
cd smart-expense-tracker

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

## ▶️ Running the app

```bash
streamlit run app.py
```

The app opens at <http://localhost:8501>. On first launch the database
`data/expenses.db` is created automatically.

**Want to explore with demo data?** Go to **Settings → Load sample data**
to add about six months of fake expenses. You can remove them later from
**Settings → Danger zone**.

To open the app on your phone, make sure the phone is on the same Wi-Fi
network and visit the *Network URL* that Streamlit prints in the terminal.

### Building the installable web app locally

```bash
python scripts/build_web.py          # creates site/
python -m http.server -d site 8000   # open http://localhost:8000
```

Pushing to `main` builds and deploys it to GitHub Pages automatically
(`.github/workflows/pages.yml`), after the tests pass.

### Building the downloadable apps

The apps are built automatically on GitHub when a version tag is pushed. The
same steps work locally (requires Node.js 24+):

```bash
python scripts/stage_desktop.py
cd desktop && npm ci && npm run dump      # offline Python runtime + packages
npx electron-builder --win                # or --mac / --linux  -> desktop/dist/
cd ../mobile && npm ci && cd ..
python scripts/build_mobile.py            # Android web bundle -> mobile/www/
```

The Android APK itself needs the Android SDK, so it is built in GitHub Actions
(`.github/workflows/release.yml`).

### Publishing a release

1. Update the version in `pyproject.toml`, `desktop/package.json`,
   `mobile/package.json` and `CHANGELOG.md`.
2. Commit, then tag and push: `git tag v1.2.0 && git push origin v1.2.0`.
3. The **Release** workflow:
   - runs the tests;
   - builds every app;
   - opens each packaged desktop app and clicks through every page,
     checking that data survives a restart and that no internet is used;
   - starts the APK in an Android emulator;
   - publishes everything on the Releases page with SHA-256 checksums.

To sign the Android app with your own key, add two repository secrets:
`ANDROID_KEYSTORE_BASE64` (the base64-encoded keystore) and
`ANDROID_KEYSTORE_PASSWORD`. Without them, the workflow publishes a
debug-signed APK. It installs fine, but updates must be signed with the same key.

### Configuration (optional)

| Environment variable | Default | Purpose |
|---|---|---|
| `EXPENSE_DB_PATH` | `data/expenses.db` | Use a different database file |
| `EXPENSE_CURRENCY` | `₹` | Currency symbol shown in the UI |

## 🧪 Running tests

```bash
pytest
```

The suite has **91 tests**:

| File | Covers |
|---|---|
| `tests/test_database.py` | Schema, CRUD, filtering, sorting, SQL-injection safety, constraints, persistence across restarts |
| `tests/test_expense.py` | Validation rules (invalid and negative amounts, dates, text), CRUD through the service layer, categories |
| `tests/test_analytics.py` | Every analytics calculation, including empty-data edge cases and CSV export |
| `tests/test_report.py` | HTML report (including escaping of user text) and CSV summary |
| `tests/test_importer.py` | CSV import: export → import round trip, duplicates, invalid rows, bad files |
| `tests/test_build_web.py` | Web build: every module shipped, placeholders filled, manifest icons present, cache-busting build ID |
| `tests/test_config.py` | Runtime detection (server, web, Android) and the database location |
| `tests/test_app.py` | Every page renders (empty and with data), the add-expense form, validation messages, search, settings |

`tests/e2e/smoke_desktop.py` is an end-to-end test for the packaged desktop
app (run by the release workflow): `pip install playwright`, then
`python tests/e2e/smoke_desktop.py "path/to/Smart Expense Tracker.exe"`.

Every test uses a **temporary database** (pytest's `tmp_path`), so running the
tests never touches your real data.

## 🛠️ Development

```bash
pip install -r requirements-dev.txt   # adds the Ruff linter
ruff check .                          # lint
ruff format .                         # auto-format
pytest                                # run tests
```

Every push and pull request runs linting and the test suite on GitHub Actions
(Python 3.11–3.14 on Linux, plus Windows). See [CONTRIBUTING.md](CONTRIBUTING.md)
for guidelines and [CHANGELOG.md](CHANGELOG.md) for release notes.

## 🔒 Privacy

- **Downloaded apps:** expenses are stored in a SQLite file in the app's private
  data folder. The apps never connect to the internet.
- **Web app:** expenses are stored only in your browser on your device.
  Nothing is sent to a server. The only network requests download the app and
  its open-source libraries (from GitHub Pages, jsDelivr and PyPI).
- **Local server:** expenses stay in `data/expenses.db` on your computer.
- `*.db` files and exported CSVs are listed in `.gitignore`, so they are never
  committed to Git.

## 📏 How much data can it hold?

There is no fixed limit on the number of expenses. Each one takes about
190 bytes, so 10 expenses a day for 10 years (about 36,500) is a 7 MB file.
The app recalculates from all your data on every click, so it slows down as
the data grows. Measured with the local server version:

| Expenses | Database size | Time per click |
|---|---|---|
| 36,560 | 6.8 MB | 1.2 s |
| 328,571 | 62 MB | 9 s |
| 1,095,024 | 208 MB | 28 s |

The downloaded apps run Python as WebAssembly, so expect them to be about
2× slower. Personal use stays fast. The app becomes sluggish above
roughly 100,000 expenses.

## 🔮 Future improvements

- Optional encrypted sync between devices
- Monthly budgets per category, with alerts when nearing a limit
- Recurring expenses (rent, subscriptions) added automatically
- Import from bank-statement formats
- Receipt photo upload
- Multi-currency support with exchange rates
- Native PDF export
- Faster first launch of the web app by self-hosting the Python runtime
- Faster analytics on very large datasets (calculating totals inside SQLite)
- Signed builds and app-store distribution (Microsoft Store, Mac App Store, Google Play, iOS App Store)

## 📄 License

Released under the MIT License. See [LICENSE](LICENSE).
