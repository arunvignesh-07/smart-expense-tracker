# 💸 Smart Expense Tracker

[![CI](https://github.com/arunvignesh-07/smart-expense-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/arunvignesh-07/smart-expense-tracker/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.68-FF4B4B?logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-D7FF64?logo=ruff&logoColor=black)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Deploy web app](https://github.com/arunvignesh-07/smart-expense-tracker/actions/workflows/pages.yml/badge.svg)](https://github.com/arunvignesh-07/smart-expense-tracker/actions/workflows/pages.yml)

A responsive personal-finance web app for recording, managing, analysing and
visualising your expenses. It is built with **Python**, **Streamlit**,
**SQLite**, **Pandas** and **Plotly**. It works on desktops, laptops, tablets
and phones, and has light and dark themes.

### 📲 [Open the app →](https://arunvignesh-07.github.io/smart-expense-tracker/)

**Install it on your computer or phone** — no Python, no account, no server.
The app runs entirely in your browser, and **your data stays on your device**.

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
| **Installable app** | Installs like a native app on Windows, macOS, Linux, Android and iOS. Works offline after the first launch. |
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
├── scripts/build_web.py   # Builds the browser version into site/
├── tests/                 # Pytest suite (uses temporary databases)
├── assets/                # Logo and README screenshots
├── data/                  # Your local database lives here (git-ignored)
├── .streamlit/config.toml # Light/dark theme configuration
├── .github/               # CI + Pages deploy workflows, issue & PR templates
├── requirements.txt       # Runtime + test dependencies
├── requirements-dev.txt   # Adds development tools (Ruff)
└── pyproject.toml         # Project metadata + pytest settings
```

### Two ways to run the same code

| | Installable web app | Local server |
|---|---|---|
| Runs on | The user's browser (Python compiled to WebAssembly via **stlite**) | Your computer (`streamlit run app.py`) |
| Data stored in | Browser storage (IndexedDB) on each device | `data/expenses.db` on your computer |
| Needs Python installed | No | Yes |
| Hosting | Static files on GitHub Pages, deployed by GitHub Actions | None |

`scripts/build_web.py` copies the app's Python files into `site/`, together with
a page that boots stlite, a web-app manifest and a service worker for
offline use. The code detects the browser via `config.IS_BROWSER` only to adjust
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

### Configuration (optional)

| Environment variable | Default | Purpose |
|---|---|---|
| `EXPENSE_DB_PATH` | `data/expenses.db` | Use a different database file |
| `EXPENSE_CURRENCY` | `₹` | Currency symbol shown in the UI |

## 🧪 Running tests

```bash
pytest
```

The suite has **87 tests**:

| File | Covers |
|---|---|
| `tests/test_database.py` | Schema, CRUD, filtering, sorting, SQL-injection safety, constraints, persistence across restarts |
| `tests/test_expense.py` | Validation rules (invalid and negative amounts, dates, text), CRUD through the service layer, categories |
| `tests/test_analytics.py` | Every analytics calculation, including empty-data edge cases and CSV export |
| `tests/test_report.py` | HTML report (including escaping of user text) and CSV summary |
| `tests/test_importer.py` | CSV import: export → import round trip, duplicates, invalid rows, bad files |
| `tests/test_build_web.py` | Web build: every module shipped, placeholders filled, manifest icons present, cache-busting build ID |
| `tests/test_app.py` | Every page renders (empty and with data), the add-expense form, validation messages, search, settings |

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

- **Installable app:** expenses are stored only in your browser on your device.
  Nothing is sent to a server. The only network requests download the app and
  its open-source libraries (from GitHub Pages, jsDelivr and PyPI).
- **Local server:** expenses stay in `data/expenses.db` on your computer.
- `*.db` files and exported CSVs are listed in `.gitignore`, so they are never
  committed to Git.

## 🔮 Future improvements

- Optional encrypted sync between devices
- Monthly budgets per category, with alerts when nearing a limit
- Recurring expenses (rent, subscriptions) added automatically
- Import from bank-statement formats
- Receipt photo upload
- Multi-currency support with exchange rates
- Native PDF export
- Faster first launch by self-hosting and preloading the Python runtime

## 📄 License

Released under the MIT License. See [LICENSE](LICENSE).
