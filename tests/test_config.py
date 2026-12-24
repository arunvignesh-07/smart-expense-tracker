"""Tests for runtime detection and the database location."""

from pathlib import Path

import config


def test_runtime_is_server_outside_the_browser(monkeypatch):
    monkeypatch.setattr(config, "IS_BROWSER", False)
    monkeypatch.setenv("EXPENSE_RUNTIME", "android")  # ignored on a normal server
    assert config.detect_runtime() == "server"


def test_runtime_comes_from_the_environment_in_the_browser(monkeypatch):
    monkeypatch.setattr(config, "IS_BROWSER", True)
    for runtime in ("web", "android"):
        monkeypatch.setenv("EXPENSE_RUNTIME", runtime)
        assert config.detect_runtime() == runtime


def test_runtime_defaults_to_web_in_a_plain_browser(monkeypatch):
    monkeypatch.setattr(config, "IS_BROWSER", True)
    monkeypatch.delenv("EXPENSE_RUNTIME", raising=False)
    assert config.detect_runtime() == "web"  # no `js` module outside Pyodide


def test_db_path_default_and_override(monkeypatch, tmp_path):
    monkeypatch.delenv("EXPENSE_DB_PATH", raising=False)
    monkeypatch.setattr(config, "IS_BROWSER", False)
    assert config.get_db_path() == config.DEFAULT_DB_PATH

    monkeypatch.setattr(config, "IS_BROWSER", True)
    assert config.get_db_path() == Path(config.BROWSER_DATA_DIR) / "expenses.db"

    custom = tmp_path / "mine.db"
    monkeypatch.setenv("EXPENSE_DB_PATH", str(custom))
    assert config.get_db_path() == custom


def test_app_version_matches_packaging_files():
    import json
    import tomllib

    root = Path(config.__file__).parent
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == config.APP_VERSION
    for package in ("desktop/package.json", "mobile/package.json"):
        data = json.loads((root / package).read_text(encoding="utf-8"))
        assert data["version"] == config.APP_VERSION, package
