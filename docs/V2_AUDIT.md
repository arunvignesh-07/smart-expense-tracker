# V2 pre-development audit

Read-only audit of v1.2.0, done on 2026-12-24 before V2 work began.
Each item is marked **Verified** (checked in code, CI logs or on disk) or
**Assumed** (inferred, not checked directly).

## 1. Application identity

| Item | Value | Source | Status |
|---|---|---|---|
| Android `appId` | `io.github.arunvignesh07.smartexpensetracker` | `mobile/capacitor.config.json`; CI copies it into the generated `build.gradle` | Verified |
| Android `androidScheme` | `https` (WebView origin `https://localhost`) | `mobile/capacitor.config.json` | Verified |
| Android `versionCode` | `major*10000 + minor*100 + patch` (1.2.0 → 10200) | `release.yml`, "Create the Android project" step | Verified |
| Electron `name` | `smart-expense-tracker` | `desktop/package.json` | Verified |
| Electron `productName` | `Smart Expense Tracker` | `desktop/package.json` | Verified |
| Electron `build.appId` | `io.github.arunvignesh07.smartexpensetracker` | `desktop/package.json` | Verified |
| Windows userData | `%APPDATA%\Smart Expense Tracker` (Electron default from `productName`; `main.js` doesn't call `app.setName`) | `desktop/build/electron/main.js`, folder on disk | Verified |
| Portable `.exe` userData | Same folder as the installed app | Not checked | Assumed |

## 2. Data storage

| Runtime | Database | Status |
|---|---|---|
| Local server | `data/expenses.db` (overridable with `EXPENSE_DB_PATH`) | Verified |
| Windows app | `/home/pyodide/data/expenses.db` → NodeFS mount → `%APPDATA%\Smart Expense Tracker\data\expenses.db` | Verified (file exists on the dev machine) |
| Android app | `/home/pyodide/data/expenses.db` → IDBFS → the WebView's IndexedDB for origin `https://localhost` | Verified (config); storage internals Assumed |

Mount points are set in `config.BROWSER_DATA_DIR`, in `stlite.desktop.nodefsMountpoints`
(`desktop/package.json`) and in `idbfsMountpoints` (`scripts/build_mobile.py`).

## 3. Schema

- Tables: `expenses` and `categories`, plus indexes `idx_expenses_date` and `idx_expenses_category` (`database.SCHEMA`).
- The schema is created with `CREATE … IF NOT EXISTS`; default categories are seeded with `INSERT OR IGNORE`.
- **No migrations and no schema version** (`PRAGMA user_version` is never set). Verified.
- `amount` is `REAL`. `expenses.category` is plain text with no foreign key.

## 4. Android signing

- `release.yml` reads `secrets.ANDROID_KEYSTORE_BASE64` and `secrets.ANDROID_KEYSTORE_PASSWORD`
  (key alias `release`). When they are missing, it falls back to a debug-signed APK with a warning. Verified.
- The repository has **0 Actions secrets** and 0 variables. Its only environment, `github-pages`, has 0 secrets. Verified.
- The v1.2.0 release run (#50069618227) logged "No release signing key configured" and ran `assembleDebug`. Verified.
- That debug key came from an ephemeral CI runner and can't be reproduced. Assumed (very likely).
- **Consequence:** v1.2.0 APK installs can't be updated in place by any future build. Users must back up
  to CSV, uninstall (which erases their data), reinstall and import. v1.2.0 is the only APK release (2 downloads).

## 5. Backup capabilities today

- Settings → **Download backup (CSV)** exports every expense (ID, date, description, category, amount,
  payment method, notes, created/updated timestamps). On Android it opens the share sheet.
- Settings → **Import from CSV** validates rows, skips duplicates and creates missing categories.
- Gap: custom categories that no expense uses are not included in the backup.

## 6. Data-loss risks

| # | Risk | Severity |
|---|---|---|
| 1 | v1.2.0 Android → any later APK needs an uninstall, which erases the data | High (verified) |
| 2 | Changing `appId` or `androidScheme` orphans Android data | High if changed |
| 3 | Changing `productName` moves the Windows userData folder | High if changed |
| 4 | Changing the mount path or DB filename orphans data on all platforms | High if changed |
| 5 | No migration system: any schema change is unversioned and can't be rolled back | Medium–High |
| 6 | CSV backup omits unused custom categories | Medium |

## 7. Required before an Android V2 release

1. Create a persistent release keystore (alias `release`), store it offline in two places, and add both secrets.
2. Make CI fail, instead of debug-signing, when the secrets are missing.
3. Publish the one-time backup → uninstall → reinstall → import steps for v1.2.0 users.

## 8. Required before any schema change

1. Track the schema version with `PRAGMA user_version`. The current schema is version 0, detected by its existing tables.
2. Before migrating, write a copy with `VACUUM INTO '<dir>/expenses.pre-v<N>-<timestamp>.db'` in the same folder. Never overwrite older copies.
3. Run numbered migrations, one transaction each, additive only (no dropped or rewritten columns).
4. Test migrations on copies of representative databases, never on real files.

## 9. Manual backup procedure (before V2 changes)

- **Windows:** close the app. **Copy** (don't move) `%APPDATA%\Smart Expense Tracker\data\expenses.db`
  and the dev `data\expenses.db` into a new dated folder outside the repo. Run `PRAGMA integrity_check`
  on the copies. Also download a CSV backup from Settings.
- **Android:** Settings → Download backup (CSV) → save it off the device. Open it and check the row count.
  Don't uninstall until the backup is confirmed.
