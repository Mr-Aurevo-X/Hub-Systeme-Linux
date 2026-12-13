# SPDX-License-Identifier: GPL-3.0-or-later
"""The GitHub update check is opt-in: no network call at startup by default."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from core import settings as app_settings


@pytest.fixture()
def settings_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "settings.json"
    monkeypatch.setattr(app_settings, "settings_path", lambda: path)
    return path


def test_default_is_off() -> None:
    assert app_settings.DEFAULTS["auto_update_on_startup"] is False


def test_first_launch_is_off(settings_file: Path) -> None:
    assert not settings_file.exists()
    assert app_settings.load_settings()["auto_update_on_startup"] is False


def test_existing_prefs_without_key_are_off(settings_file: Path) -> None:
    settings_file.write_text(json.dumps({"language": "en", "language_chosen": True}), encoding="utf-8")
    assert app_settings.load_settings()["auto_update_on_startup"] is False


@pytest.mark.parametrize("value", [True])
def test_explicit_opt_in_is_kept(settings_file: Path, value: Any) -> None:
    settings_file.write_text(json.dumps({"auto_update_on_startup": value}), encoding="utf-8")
    assert app_settings.load_settings()["auto_update_on_startup"] is True


@pytest.mark.parametrize("value", [False, "yes", 1, None])
def test_non_true_values_are_off(settings_file: Path, value: Any) -> None:
    settings_file.write_text(json.dumps({"auto_update_on_startup": value}), encoding="utf-8")
    assert app_settings.load_settings()["auto_update_on_startup"] is False


def test_startup_check_does_nothing_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    main_window = pytest.importorskip("ui.main_window")
    from core import updater

    def boom(*_a: Any, **_k: Any) -> None:
        raise AssertionError("network check must not run when opt-in is off")

    started: list[object] = []
    monkeypatch.setattr(updater, "check_for_update", boom)
    monkeypatch.setattr(main_window, "run_in_thread", lambda *a, **k: started.append(a))

    class Fake:
        _settings: dict[str, Any] = {}

    assert main_window.MainWindow._maybe_check_updates(Fake()) is False
    Fake._settings = {"auto_update_on_startup": False}
    assert main_window.MainWindow._maybe_check_updates(Fake()) is False
    assert started == []

    Fake._settings = {"auto_update_on_startup": True}
    main_window.MainWindow._maybe_check_updates(Fake())
    assert len(started) == 1  # opt-in: runs off the UI thread
