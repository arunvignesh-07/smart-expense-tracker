# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [2.0.0] - 2026-12-26

### Upgrading on Android
- **Android users of 1.2.0 can't update in place.** 1.2.0 was signed with a temporary key, so
  Android won't install 2.0.0 over it, and uninstalling deletes the expenses on the phone.
  Download a CSV backup in 1.2.0 first, then uninstall, install 2.0.0 and import the backup
  (Settings → Data & Privacy → Restore a backup). The release notes have step-by-step
  instructions. Windows users update as usual and keep their data.

### Added
- Settings → Storage: real storage figures (database size, expense and category counts,
  backups, temporary files, and free disk space where it can be measured).
- On-device backups: create a verified copy of your database, download it, or delete it.
- Restore from a backup (Settings → Storage). The backup is checked first, a safety backup of
  your current data is made automatically, and the result is verified; if anything goes wrong,
  your data is put back exactly as it was.
- Add a backup file (.db), for example one downloaded on another device or before reinstalling.
- Reset application (Settings → Data & Privacy): delete all expenses to start fresh. You need to type
  DELETE ALL DATA and confirm once more. A safety backup is made first so the reset can be undone,
  and categories, preferences and backups are kept. This replaces the old "Delete all expenses"
  option, which made no safety backup.
- Storage warnings against a 200 MB app storage budget: a warning at 75 % and a critical alert at 90 %.
  They appear as a one-time alert, a dismissible Dashboard banner and in Settings → Storage.
- Clear temporary data, which never deletes expenses, categories, preferences or backups.
- If saving fails (for example, because storage is full), the app explains what happened and
  keeps what you typed.
- Display preferences in Settings → Customization, saved on the device and kept after restarts:
  accent colour, font size, compact mode, interface animations, dashboard layout (Default or
  Compact), date format and number format (International or Indian grouping).
- Choose whether the sidebar starts expanded, collapsed or automatic (Settings → Customization).
- Settings shows which theme (light or dark) is active.
- Categories page: manage categories and see how many expenses and how much spending each one has.
- About section showing the app version, how the app is running, the developer and the license.

### Changed
- Downloadable apps are now provided for Windows and Android only. The macOS and Linux apps are
  discontinued: 1.2.0 keeps working on those computers, and you can move to the web app by
  downloading a CSV backup in 1.2.0 and importing it there.
- New sidebar layout: Dashboard, Transactions, Analytics and Reports, then Financial management
  (Categories) and Preferences (Settings). **Add expense** is now a button at the top right of every page.
- Phone layout: a top bar (logo, **+ Add**, ⋮ menu), a bottom navigation bar (Dashboard,
  Transactions, Analytics, Settings), and a navigation drawer that opens when you tap the logo
  and closes after you pick a page.
- Settings is split into sections (Customization, Categories, Data & Privacy, Storage, About),
  and it stays on the selected section after an action.
- New logo: a purple-to-blue wallet with a pie chart and rising bars, in the sidebar, the
  phone top bar, the browser tab and the Windows and Android app icons. In dark theme the
  app name is shown in a lighter colour.
- Branded startup screen: the new logo, app name and tagline on a dark navy background, with
  a progress bar that follows the app's real startup steps. If startup fails, it says so and
  offers **Try again**. Animations are turned off when your device asks for reduced motion.
- Loading sample data when you already have expenses now asks for confirmation first.

### Fixed
- The ⋮ menu (top right) is visible again, so you can switch between light, dark and system
  themes. It was hidden in 1.2.0.
- The loading screen no longer disappears early and leaves a grey placeholder page showing
  while the app is still starting.
- In narrow windows (for example the Windows app with display scaling), the sidebar now closes
  after you choose a page instead of staying over it.
- The Windows app's window is titled "Smart Expense Tracker" while it starts, instead of
  "Stlite Desktop".

## [1.2.0] - 2026-12-17

### Added
- Downloadable apps that work completely offline (no internet needed, ever):
  - Windows installer and portable `.exe`
  - macOS `.dmg` for Apple Silicon and Intel Macs
  - Linux `.AppImage`
  - Android `.apk`
- Each app bundles its own Python runtime and keeps data in a private
  SQLite database on the device.
- Download buttons (CSV export, backup) open the share sheet on Android.
- Release workflow: builds every app, smoke-tests the packaged desktop apps
  on Windows, macOS and Linux and the APK in an Android emulator, then
  publishes them on the GitHub Releases page with SHA-256 checksums.

### Changed
- The Settings page explains where each version of the app stores its data.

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
