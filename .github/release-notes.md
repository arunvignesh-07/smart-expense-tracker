> [!WARNING]
> **Updating from 1.2.0 on Android? Back up first.** You can't install {{VERSION}} over your current version. Save a backup, uninstall, install {{VERSION}}, then restore your backup ([steps below](#updating-from-120-on-android)). **Uninstalling deletes every expense stored on your phone.** Windows users don't need to do this.

## Download

Pick the file for your device below (under **Assets**). Every app works **completely offline**: your expenses are stored only on your device and never uploaded.

| Device | File |
| --- | --- |
| **Windows 10/11** (installer, recommended) | `SmartExpenseTracker-{{VERSION}}-Windows-Setup.exe` |
| **Windows** (portable, no install) | `SmartExpenseTracker-{{VERSION}}-Windows-Portable.exe` |
| **Mac with Apple Silicon** (M1 or newer) | `SmartExpenseTracker-{{VERSION}}-macOS-arm64.dmg` |
| **Mac with Intel** | `SmartExpenseTracker-{{VERSION}}-macOS-x64.dmg` |
| **Linux** | `SmartExpenseTracker-{{VERSION}}-Linux-x64.AppImage` |
| **Android 8+** | `SmartExpenseTracker-{{VERSION}}-Android.apk` |
| **iPhone / iPad** | No download needed: open the [web app](https://arunvignesh-07.github.io/smart-expense-tracker/) in Safari → Share → *Add to Home Screen*. It also works offline after the first visit. |

The first launch takes about 10 seconds while the built-in Python engine starts.

### First-time install warnings

The apps are free and open source but not signed with a paid certificate, so your device asks you to confirm once:

- **Windows** – "Windows protected your PC": click **More info → Run anyway**.
- **macOS** – "cannot be opened because Apple cannot check it": open **System Settings → Privacy & Security**, scroll down and click **Open Anyway** (or right-click the app → **Open**).
- **Linux** – make the file executable: `chmod +x SmartExpenseTracker-*.AppImage`, then run it.
- **Android** – allow your browser or file manager to **install unknown apps** when prompted.

Verify a download with `SHA256SUMS.txt` if you like.

## Updating from 1.2.0 on Android

You can't update over 1.2.0: you need to save a backup, uninstall the old app, install {{VERSION}}, and then restore your backup. It takes about five minutes.

Why: version 1.2.0 was signed with a temporary key, and Android only installs an update over an app signed with the same key. If you try to install {{VERSION}} over it, you'll see **"App not installed"**. From {{VERSION}} on, the Android app is signed with a permanent key, so future updates install over it normally and keep your data.

> [!CAUTION]
> **Uninstalling the app deletes every expense stored on your phone.** Don't uninstall until you've saved your backup and checked that the file is there.

### 1. Save a backup (in 1.2.0)
1. Open Smart Expense Tracker and go to **Settings**.
2. Tap **Download backup (CSV)**.
3. In the menu that opens, pick a place to keep the file outside the app, such as **Save to Downloads**, **Google Drive**, or by emailing it to yourself.
4. Check that the file is there. It's called `expense_backup_` followed by today's date, for example `expense_backup_20270115.csv`.

**Custom categories:** if you made your own categories but haven't used them yet, write their names down. The backup only includes categories that at least one expense uses.

### 2. Reinstall
5. Uninstall Smart Expense Tracker.
6. Download `SmartExpenseTracker-{{VERSION}}-Android.apk` from **Assets** above and install it. Android may ask you to allow installs from this source.

### 3. Restore your backup (in {{VERSION}})
7. Open the app and go to **Settings → Data & Privacy → Restore a backup**.
8. Choose your backup file and tap **Import expenses**. The app tells you how many expenses it imported.
9. Open **Transactions** and check that the total number of expenses matches what you had before.
10. Add back any custom categories you wrote down in step 1.

### If something goes wrong
- **Keep the backup file** until you've checked that everything is back.
- **Importing again is safe.** Expenses already in the app are skipped, not copied twice.

## What's new
