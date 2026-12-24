"""Settings, grouped into sections: customization, categories, data & privacy, about.

Only the selected section is rendered, so heavy work (such as building the
CSV backup) runs only when that section is open.
"""

from __future__ import annotations

from datetime import date
from html import escape

import streamlit as st

import analytics
import preferences
import storage
import storage_alerts
from config import APP_DEVELOPER, APP_NAME, APP_VERSION, RUNTIME, get_db_path
from database import DatabaseError, check_database_file
from expense import ValidationError
from importer import import_expenses
from sample_data import generate_sample_expenses
from ui.components import (
    Kpi,
    flash,
    fmt_date,
    get_manager,
    kpi_grid,
    money,
    page_header,
    section,
    show_flash,
)
from ui.views.categories import categories_card

STORAGE_NOTES = {
    "server": "Database file: `{path}`",
    "web": (
        "Data lives in this browser only. It isn't uploaded anywhere and isn't "
        "shared between devices. Clearing this site's browser data erases it, so "
        "download a backup now and then."
    ),
    "desktop": (
        "Data is a file in this app's data folder on this computer "
        r"(Windows: %APPDATA%\Smart Expense Tracker\data, macOS: "
        "~/Library/Application Support/Smart Expense Tracker/data, Linux: "
        "~/.config/Smart Expense Tracker/data). It is never "
        "uploaded, and it is kept when you update or uninstall the app."
    ),
    "android": (
        "Data is stored inside this app on your phone and never uploaded. "
        "Uninstalling the app erases it, so download a backup first."
    ),
}

RUNTIME_LABELS = {
    "server": "Development server",
    "desktop": "Desktop app",
    "android": "Android app",
    "web": "Web app",
}

SECTION_KEY = "settings_section"


PREF_KEYS = (
    "accent",
    "font_size",
    "compact_mode",
    "animations",
    "dashboard_layout",
    "date_format",
    "number_format",
    "sidebar",
)


def _customization(manager) -> None:
    with st.container(border=True):
        section("Theme", "Light, dark, or follow your device")
        current = getattr(st.context.theme, "type", None)
        if current:
            st.write(f"Current theme: **{current.capitalize()}**")
        st.write(
            "Open the **⋮ menu** (top right) and choose **System**, **Light** or **Dark**. "
            "*System* follows your device. This device remembers your choice."
        )

    prefs = preferences.load()
    with st.container(border=True):
        section("Display preferences", "Saved on this device and kept after restarts")
        with st.form("preferences_form", border=False):
            values = _preference_fields(prefs)
            saved = st.form_submit_button(
                "Save preferences", type="primary", icon=":material/save:", width="stretch"
            )
        if saved:
            try:
                preferences.save(preferences.Preferences(**values))
            except OSError as exc:
                st.error(f"Couldn't save your preferences: {exc}. Your choices are still shown.")
            else:
                flash("Preferences saved")
                st.rerun()

        if st.button("Restore defaults", icon=":material/restart_alt:", width="stretch"):
            try:
                preferences.save(preferences.DEFAULTS)
            except OSError as exc:
                st.error(f"Couldn't restore the defaults: {exc}")
            else:
                for name in PREF_KEYS:
                    st.session_state.pop(f"pref_{name}", None)
                flash("Preferences restored to defaults")
                st.rerun()


def _radio(label: str, options, current: str, name: str, **kwargs):
    options = list(options)
    return st.radio(
        label, options, index=options.index(current), horizontal=True, key=f"pref_{name}", **kwargs
    )


def _preference_fields(prefs: preferences.Preferences) -> dict:
    swatches = "".join(
        f'<span title="{name}" style="display:inline-block;width:1.1rem;height:1.1rem;'
        f'border-radius:50%;margin-right:.35rem;background:{hex_}"></span>'
        for name, hex_ in preferences.ACCENTS.items()
    )
    st.html(f"<div>{swatches}</div>")
    values = {
        "accent": _radio(
            "Accent colour",
            preferences.ACCENTS,
            prefs.accent,
            "accent",
            help="Used for charts, cards and highlights.",
        ),
        "font_size": _radio("Font size", preferences.FONT_SIZES, prefs.font_size, "font_size"),
        "dashboard_layout": _radio(
            "Dashboard layout",
            preferences.DASHBOARD_LAYOUTS,
            prefs.dashboard_layout,
            "dashboard_layout",
            help="Compact shows the key figures and the two main charts only.",
        ),
    }
    values["sidebar"] = _radio(
        "Sidebar when the app opens",
        preferences.SIDEBAR_STATES,
        prefs.sidebar,
        "sidebar",
        help="Automatic opens it on wide screens and hides it on phones.",
    )
    sample_date = date(2026, 3, 31)
    values["date_format"] = _radio(
        "Date format",
        preferences.DATE_FORMATS,
        prefs.date_format,
        "date_format",
        format_func=lambda f: f"{f}  ({sample_date.strftime(preferences.DATE_FORMATS[f][0])})",
    )
    values["number_format"] = _radio(
        "Number format",
        preferences.NUMBER_FORMATS,
        prefs.number_format,
        "number_format",
        format_func=lambda f: f"{f}  ({preferences.group_digits(1234567, 0, f == 'Indian')})",
    )
    values["compact_mode"] = st.toggle(
        "Compact mode",
        value=prefs.compact_mode,
        key="pref_compact_mode",
        help="Tighter spacing so more fits on screen.",
    )
    values["animations"] = st.toggle(
        "Interface animations",
        value=prefs.animations,
        key="pref_animations",
        help="Animations are always off if your device asks for reduced motion.",
    )
    return values


def _categories(manager) -> None:
    categories_card(manager)


def _data_privacy(manager) -> None:
    expenses = manager.list_expenses()
    count = len(expenses)
    with st.container(border=True):
        section("Your data", f"{count:,} expenses saved privately on this device")
        st.caption(STORAGE_NOTES.get(RUNTIME, "").format(path=get_db_path()))
        st.download_button(
            "Download backup (CSV)",
            data=analytics.to_csv_bytes(expenses),
            file_name=f"expense_backup_{date.today():%Y%m%d}.csv",
            mime="text/csv",
            icon=":material/backup:",
            width="stretch",
            disabled=count == 0,
        )

    with st.container(border=True):
        section("Restore a backup", "Import expenses from a CSV file")
        _import_form(manager)

    with st.container(border=True):
        section("Sample data", "About six months of fake expenses to explore the app")
        # Sample rows go into the same database as real expenses, so make
        # mixing them in a deliberate choice once real data exists.
        confirmed = count == 0 or st.checkbox(
            "I understand sample expenses will be mixed with my real ones",
            key="confirm_sample",
        )
        if st.button(
            "Load sample data", icon=":material/dataset:", width="stretch", disabled=not confirmed
        ):
            added = manager.db.add_expenses_bulk(generate_sample_expenses())
            st.session_state.pop("confirm_sample", None)
            flash(f"Added {added} sample expenses")
            st.rerun()

    _reset_section(manager, expenses)


RESET_PHRASE = "DELETE ALL DATA"


def _reset_section(manager, expenses) -> None:
    """Reset Application (spec §3.6): delete every expense, keep everything else."""
    count = len(expenses)
    with st.expander("Reset application", icon=":material/restart_alt:"):
        st.write("Start fresh by deleting all your expenses.")
        if count:
            first, last = expenses["expense_date"].min(), expenses["expense_date"].max()
            deleted = (
                f"all **{count:,} expenses** ({money(expenses['amount'].sum(), 2)} in total, "
                f"{fmt_date(first.date())} to {fmt_date(last.date())}). Dashboard totals, "
                "charts and reports start again from zero."
            )
        else:
            deleted = "nothing: there are no expenses."
        st.markdown(
            f"- **Deleted:** {deleted}\n"
            "- **Kept:** your categories, your preferences (theme, accent colour, display "
            "settings) and every backup on this device."
        )
        st.info(
            "Download a backup first (above). A safety backup is also made automatically "
            "before anything is deleted, so you can undo the reset in Settings → Storage.",
            icon=":material/info:",
        )
        typed = st.text_input(f"Type {RESET_PHRASE} to continue", key="reset_confirm_text")
        if st.button(
            "Reset application…",
            type="primary",
            icon=":material/restart_alt:",
            width="stretch",
            disabled=typed.strip() != RESET_PHRASE or count == 0,
            key="reset_open",
        ):
            _reset_dialog(manager, count)


@st.dialog("Reset application?")
def _reset_dialog(manager, count: int) -> None:
    """Final, explicit confirmation before the reset runs."""
    st.write(
        f"This permanently deletes **all {count:,} expenses** from this device. "
        "Categories, preferences and backups are kept."
    )
    st.caption("A verified safety backup of your current data is made first.")
    cancel, confirm = st.columns(2)
    if cancel.button("Cancel", width="stretch", key="reset_cancel"):
        st.session_state.pop("reset_confirm_text", None)
        st.rerun()
    if confirm.button(
        f"Delete {count:,} expenses", type="primary", width="stretch", key="reset_final"
    ):
        try:
            result = storage.reset_financial_data(manager.db)
        except storage.StorageError as exc:
            st.error(str(exc))
            return
        st.session_state.pop("reset_confirm_text", None)
        flash(
            f"Deleted {result.deleted:,} expenses. To undo, restore backup "
            f"{result.safety_backup.name} in Settings → Storage.",
            icon="🗑️",
        )
        st.rerun()


def _import_form(manager) -> None:
    st.write(
        "Restore a backup or move data from another device. Use a CSV exported "
        "from this app, or any file with **Date, Description, Category, Amount** "
        "columns. Expenses already here are skipped."
    )
    uploaded = st.file_uploader("CSV file", type=["csv"], key="import_file")
    if uploaded is not None and st.button(
        "Import expenses", type="primary", icon=":material/upload:", width="stretch"
    ):
        try:
            result = import_expenses(manager, uploaded.getvalue())
        except ValidationError as exc:
            st.error(str(exc))
            return
        except DatabaseError as exc:
            st.error(storage.save_failure_message(exc))
            return
        parts = [f"Imported {result.added} expense(s)"]
        if result.duplicates:
            parts.append(f"skipped {result.duplicates} already present")
        if result.new_categories:
            parts.append(f"added categories: {', '.join(result.new_categories)}")
        (st.success if result.added or result.duplicates else st.warning)("; ".join(parts) + ".")
        if result.errors:
            st.warning(f"{result.failed} row(s) were skipped because of errors:")
            st.code("\n".join(result.errors[:20]), language=None)


DEVICE_STORAGE_NOTES = {
    "desktop": (
        "The app can't read your disk's free space, so these figures cover only "
        "the files this app stores."
    ),
    "android": (
        "Android doesn't let the app read your phone's free space, so these figures "
        "cover only the files this app stores. For the full picture, see Android "
        "Settings → Apps → Smart Expense Tracker → Storage."
    ),
    "web": "Browsers don't share free-space figures here; these cover only this app's files.",
}

BACKUP_NOTES = {
    "android": (
        "Backups stay inside the app, so **uninstalling the app removes them**. "
        "Download a copy to keep one safe."
    ),
    "desktop": "Backups are kept in the app's data folder. Download a copy to keep one elsewhere.",
    "server": "Backups are kept in the `backups` folder next to the database file.",
}


def _storage(manager) -> None:
    report = storage.report()
    counts = check_database_file(manager.db.db_path)
    kpi_grid(
        [
            Kpi("App data", storage.human_size(report.total), "All files this app stores"),
            Kpi(
                "Database",
                storage.human_size(report.database),
                f"{counts.expenses:,} expenses · {counts.categories} categories",
            ),
            Kpi(
                "Backups",
                storage.human_size(report.backups_total),
                f"{len(report.backups)} on this device",
            ),
            Kpi(
                "Temporary files",
                storage.human_size(report.temporary_total),
                f"{len(report.temporary)} file(s)",
            ),
        ]
    )

    with st.container(border=True):
        status = storage_alerts.check(report.total)
        section("App storage budget", "A fixed budget for this app's files, not your device")
        st.progress(
            min(status.percent / 100, 1.0),
            text=(
                f"{storage.human_size(status.used)} of {storage.human_size(status.budget)} "
                f"used ({status.percent:.1f}%)"
            ),
        )
        if status.level != "normal":
            (st.error if status.level == "critical" else st.warning)(storage_alerts.message(status))

    with st.container(border=True):
        section("Device storage")
        if report.disk:
            used = report.disk.total - report.disk.free
            st.progress(
                min(used / report.disk.total, 1.0) if report.disk.total else 0.0,
                text=(
                    f"{storage.human_size(report.disk.free)} free of "
                    f"{storage.human_size(report.disk.total)} on the drive that holds your data"
                ),
            )
        else:
            st.caption(DEVICE_STORAGE_NOTES.get(RUNTIME, DEVICE_STORAGE_NOTES["web"]))

    _backups_card(manager, report.backups)
    _temporary_card(report)


BACKUP_KIND = {
    "pre-restore": "safety copy before a restore",
    "pre-reset": "safety copy before a reset",
    "uploaded": "added from a file",
}


def _backup_label(info: storage.FileInfo) -> str:
    kind = next((v for k, v in BACKUP_KIND.items() if f"-{k}" in info.name), "")
    when = f"{fmt_date(info.modified.date())} {info.modified:%H:%M:%S}"
    return f"{when} · {storage.human_size(info.size)}" + (f" · {kind}" if kind else "")


def _backups_card(manager, backups: list[storage.FileInfo]) -> None:
    with st.container(border=True):
        section("Backups on this device", "Verified copies of your whole database")
        st.caption(BACKUP_NOTES.get(RUNTIME, ""))
        if st.button(
            "Create backup now", icon=":material/backup:", width="stretch", key="backup_create"
        ):
            try:
                info, check = storage.create_backup(manager.db)
            except storage.StorageError as exc:
                st.error(str(exc))
            else:
                flash(f"Backup created and verified: {check.expenses:,} expenses ({info.name})")
                st.rerun()

        if backups:
            _backup_actions(manager, backups)
        else:
            st.caption("No backups yet.")

        with st.expander("Add a backup file", icon=":material/upload_file:"):
            st.write(
                "Add a `.db` backup you downloaded earlier, for example from another device "
                "or before reinstalling. It is checked and added to the list above; your "
                "current data isn't changed until you restore it."
            )
            uploaded = st.file_uploader("Backup file (.db)", type=["db"], key="backup_upload")
            if uploaded is not None and st.button(
                "Add to backups", icon=":material/add:", width="stretch", key="backup_add"
            ):
                try:
                    info, check = storage.add_backup_file(uploaded.getvalue())
                except storage.StorageError as exc:
                    st.error(str(exc))
                else:
                    flash(f"Backup added: {check.expenses:,} expenses ({info.name})")
                    st.rerun()


def _backup_actions(manager, backups: list[storage.FileInfo]) -> None:
    by_name = {b.name: b for b in backups}
    chosen = st.selectbox(
        "Backup",
        list(by_name),
        key="backup_choice",
        format_func=lambda n: _backup_label(by_name[n]),
    )
    contents = storage.inspect_backup(chosen)
    if contents.ok:
        st.caption(f"Contains {contents.expenses:,} expenses and {contents.categories} categories.")
    else:
        st.warning(f"This backup can't be restored. {contents.error}")

    st.download_button(
        "Download this backup",
        data=storage.read_backup(chosen),
        file_name=chosen,
        mime="application/vnd.sqlite3",
        icon=":material/download:",
        width="stretch",
        key="backup_download",
    )

    with st.expander("Restore this backup", icon=":material/settings_backup_restore:"):
        current = manager.count()
        st.write(
            f"Your current data ({current:,} expenses) will be **replaced** by this backup. "
            "A verified safety backup of your current data is made first, so you can undo "
            "this by restoring that safety backup."
        )
        confirm = st.text_input("Type RESTORE to confirm", key="backup_confirm_restore")
        if st.button(
            "Restore backup",
            type="primary",
            icon=":material/settings_backup_restore:",
            width="stretch",
            disabled=confirm.strip() != "RESTORE" or not contents.ok,
            key="backup_restore",
        ):
            try:
                result = storage.restore_backup(manager.db, chosen)
            except storage.StorageError as exc:
                st.error(str(exc))
            else:
                st.session_state.pop("backup_confirm_restore", None)
                flash(
                    f"Restored {result.restored.expenses:,} expenses. Your previous data "
                    f"is kept in backup {result.safety_backup.name}."
                )
                st.rerun()

    with st.expander("Delete this backup", icon=":material/delete:"):
        confirm_delete = st.checkbox("I want to delete this backup", key="backup_confirm_delete")
        if st.button(
            "Delete backup",
            icon=":material/delete:",
            width="stretch",
            disabled=not confirm_delete,
            key="backup_delete",
        ):
            try:
                storage.delete_backup(chosen)
            except (storage.StorageError, OSError) as exc:
                st.error(f"Couldn't delete the backup: {exc}")
            else:
                st.session_state.pop("backup_confirm_delete", None)
                flash(f"Backup deleted: {chosen}", icon="🗑️")
                st.rerun()


def _temporary_card(report: storage.StorageReport) -> None:
    with st.container(border=True):
        section("Temporary data", "Leftovers from interrupted saves")
        st.caption(
            "Clearing temporary data never deletes expenses, categories, preferences or backups."
        )
        if RUNTIME == "android":
            st.caption(
                "Files you share from the app are also kept in Android's cache, which "
                "Android clears automatically when space runs low."
            )
        if st.button(
            "Clear temporary data",
            icon=":material/cleaning_services:",
            width="stretch",
            disabled=report.temporary_total == 0,
            key="temp_clear",
        ):
            freed = storage.clear_temporary_files()
            flash(f"Cleared {storage.human_size(freed)} of temporary data")
            st.rerun()


def _about(manager) -> None:
    with st.container(border=True):
        section(APP_NAME)
        rows = {
            "Version": APP_VERSION,
            "Running as": RUNTIME_LABELS.get(RUNTIME, RUNTIME),
            "Developer": APP_DEVELOPER,
            "License": "MIT",
        }
        st.html(
            '<table style="width:100%">'
            + "".join(
                f'<tr><td style="opacity:.7;padding:.25rem 0">{escape(k)}</td>'
                f'<td style="text-align:right">{escape(v)}</td></tr>'
                for k, v in rows.items()
            )
            + "</table>"
        )
        st.caption("Works offline. Your expenses stay on this device and are never uploaded.")


SECTIONS = {
    "Customization": (":material/palette:", _customization),
    "Categories": (":material/category:", _categories),
    "Data & Privacy": (":material/shield:", _data_privacy),
    "Storage": (":material/storage:", _storage),
    "About": (":material/info:", _about),
}


def render() -> None:
    show_flash()
    manager = get_manager()
    page_header("Settings", "Customization, categories, data, storage and app information")

    # The widget key keeps the chosen section across reruns (e.g. after adding
    # a category); ``required`` stops the active section from being deselected.
    choice = st.segmented_control(
        "Section",
        list(SECTIONS),
        default="Customization",
        required=True,
        format_func=lambda name: f"{SECTIONS[name][0]} {name}",
        key=SECTION_KEY,
        label_visibility="collapsed",
    )
    SECTIONS[choice][1](manager)
