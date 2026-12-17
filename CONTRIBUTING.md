# Contributing

Thanks for your interest in improving Smart Expense Tracker!

## Development setup

```bash
git clone https://github.com/arunvignesh-07/smart-expense-tracker.git
cd smart-expense-tracker
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1   ·   macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Before opening a pull request

```bash
ruff check .          # lint
ruff format .         # auto-format
pytest                # all tests must pass
```

## Building the apps

The downloadable apps are built by `.github/workflows/release.yml` when a
version tag (`v1.2.3`) is pushed. You can start the same workflow from the
**Actions** tab with *Run workflow*. That builds and tests everything without
publishing, so use it to check packaging changes. The README describes how to
build the desktop apps and the Android bundle locally.

The apps pin their own package versions. If you change a Python dependency,
update it in `requirements.txt`, in `REQUIREMENTS` in `scripts/build_web.py`
and in `desktop/package.json`. When upgrading stlite, keep
`@stlite/desktop` (in `desktop/package.json`) and `@stlite/browser` (in
`mobile/package.json`) on the same Streamlit version.
`scripts/build_mobile.py` stops with an error if they differ.

## Guidelines

- Keep the layers separate: SQL only in `database.py`, business rules in
  `expense.py`, calculations in `analytics.py`, Streamlit code only in `ui/`.
- Always use `?` placeholders in SQL; never build queries with f-strings from user input.
- Add or update tests for every behaviour change.
- Check UI changes at phone (~375px), tablet (~768px) and desktop widths, in
  both light and dark themes.
- Never commit database files or real financial data.

## Commit messages

Use the imperative mood ("Add budget alerts", not "Added budget alerts") and
keep the first line under about 70 characters.
