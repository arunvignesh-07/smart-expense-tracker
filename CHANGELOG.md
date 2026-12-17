# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project uses [Semantic Versioning](https://semver.org/).

## [1.1.0] - 2026-12-17

### Added
- Installable web app (PWA) that runs entirely in the browser via stlite:
  works on Windows, macOS, Linux, Android and iOS, offline after first launch,
  with data stored privately on each device.
- GitHub Pages deployment workflow (tests must pass before deploying).
- CSV backup download and CSV import with validation and duplicate detection.
- Tests for the importer and the web build (87 tests in total).

## [1.0.0] - 2026-12-17

### Added
- Dashboard with KPI cards, monthly, category and daily charts, and recent transactions.
- Add, edit and delete expenses with validation and a confirmation dialog.
- Default and custom categories.
- Search, filtering (category, payment method, date range) and sorting.
- Analytics: category and payment breakdowns, trends, weekday averages,
  highest and lowest expenses, month-to-month comparison.
- Reports: monthly HTML report plus CSV exports.
- Light and dark themes; responsive layout for desktop, tablet and phone.
- SQLite persistence with parameterised queries.
- Pytest suite (77 tests) and GitHub Actions CI with Ruff linting.
