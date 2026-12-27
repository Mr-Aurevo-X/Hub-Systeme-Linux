# SPDX-License-Identifier: GPL-3.0-or-later
"""English mode shows no French text; the publisher is displayed as Mr-Aurevo."""

from __future__ import annotations

import ast
import re
import string
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from core import (
    backup,
    cleaner,
    compat,
    firewall,
    health,
    host,
    i18n,
    logs,
    machine_sheet,
    monitoring,
    packages,
    report,
    updater,
    users,
)

ROOT = Path(__file__).resolve().parents[1]
_ACCENTS = re.compile(r"[àâçèéêëîïôùûœÀÂÇÈÉÊÎÔ«»]")
_BRAND = re.compile(r"Hub (Sécurité|Système)")

# Not shown on screen: needles searched in command output, launch-log markers.
_NOT_DISPLAYED = {
    "opération non permise",
    "devez être root",
    "accès refusé",
    "fenêtre ouverte",
    "Français",
}


@pytest.fixture
def english() -> Iterator[None]:
    previous = i18n.get_language()
    i18n.set_language("en")
    yield
    i18n.set_language(previous)


def _sources() -> list[Path]:
    files = [*(ROOT / "core").glob("*.py"), *(ROOT / "ui").rglob("*.py")]
    return [path for path in files if path.name != "i18n.py"]


def _fields(text: str) -> set[str]:
    return {name for _lit, name, _spec, _conv in string.Formatter().parse(text) if name}


def test_fr_en_keys_and_placeholders_match() -> None:
    fr, en = i18n._STRINGS["fr"], i18n._STRINGS["en"]
    assert set(fr) == set(en)
    assert [key for key in fr if _fields(fr[key]) != _fields(en[key])] == []


def test_english_table_has_no_french() -> None:
    allowed = {"lang_fr", "welcome_lang", "welcome_lang_body"}
    bad = {
        key: text
        for key, text in i18n._STRINGS["en"].items()
        if key not in allowed
        and (
            _ACCENTS.search(_BRAND.sub("", text))
            or re.search(r"\b(Emplacement|virgules|Import parc|introuvable|invalide)\b", text)
        )
    }
    assert bad == {}


def test_translation_keys_used_in_code_exist() -> None:
    missing = []
    for path in _sources():
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            if ast.unparse(node.func) not in {"t", "i18n.t"}:
                continue
            if isinstance(node.args[0], ast.Subscript):
                continue  # key read from a table: see test_cleaner_labels_follow_language
            for arg in ast.walk(node.args[0]):
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    if re.fullmatch(r"[a-z0-9]+(_[a-z0-9]+)+", arg.value) and arg.value not in i18n._STRINGS["fr"]:
                        missing.append(f"{path.name}: {arg.value}")
    assert missing == []


def test_no_accented_literal_outside_the_table() -> None:
    found = []
    for path in _sources():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docstrings = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                # Shell comments inside generated scripts are not displayed.
                text = re.sub(r"(?m)^\s*# .*$", "", _BRAND.sub("", node.value))
                if _ACCENTS.search(text) and node.value not in _NOT_DISPLAYED:
                    found.append(f"{path.name}:{node.lineno}: {node.value[:60]}")
    assert found == []


def test_firewall_messages_follow_language(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(firewall, "detect_backend", lambda: "ufw")
    monkeypatch.setattr(firewall, "_systemd_ufw_active", lambda: True)
    monkeypatch.setattr(firewall, "_run_ufw_status", lambda *, privileged: ("ERROR: You need to be root", 1))
    previous = i18n.get_language()
    try:
        i18n.set_language("en")
        assert firewall.status()["message"] == "UFW needs admin rights to list the rules"
        i18n.set_language("fr")
        assert firewall.status()["message"] == "UFW exige les droits admin pour lister les règles"
    finally:
        i18n.set_language(previous)


def test_cleaner_labels_follow_language(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cleaner, "_whitelist_paths", dict)
    previous = i18n.get_language()
    try:
        i18n.set_language("en")
        labels = {row["id"]: row["label"] for row in cleaner.scan()}
        assert labels["journal_vacuum"] == "Vacuum journald (7 days)"
        assert labels["browser_caches"] == "Browser caches"
        i18n.set_language("fr")
        labels = {row["id"]: row["label"] for row in cleaner.scan()}
        assert labels["journal_vacuum"] == "Vacuum journald (7 jours)"
        assert labels["thumbnails"] == "Miniatures (~/.cache/thumbnails)"
    finally:
        i18n.set_language(previous)


@pytest.mark.parametrize(
    ("system_text", "source", "message"),
    [("line\n", "system + user", False), ("", "user", True)],
)
def test_logs_source_in_english(
    english: None, monkeypatch: pytest.MonkeyPatch, system_text: str, source: str, message: bool
) -> None:
    def fake_run(cmd: list[str], *, timeout: float) -> subprocess.CompletedProcess[str]:
        out = "line\n" if "--user" in cmd else system_text
        return subprocess.CompletedProcess(cmd, 0, out, "")

    monkeypatch.setattr(logs.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(logs, "_run_journalctl", fake_run)
    result = logs.read_journal()
    assert result["source"] == source
    assert result["message"].startswith("User journal only") is message


def test_core_errors_in_english(english: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(backup, "detect_backend", lambda: "none")
    assert backup.status()["message"] == "No snapshot backend (install timeshift or snapper)."
    with pytest.raises(cleaner.CleanerError, match="No valid cleanup target"):
        cleaner.clean([])
    monkeypatch.setattr(users.shutil, "which", lambda _name: None)
    assert i18n.t("err_cmd_not_found", name="pkexec") == "pkexec not found"
    monkeypatch.setattr(compat.host, "is_flatpak", lambda: True)
    monkeypatch.setattr(compat, "_host_shell_works", lambda: False)
    monkeypatch.setattr(compat, "_which_many", lambda _names: {})
    warnings = compat.collect_startup_compatibility()["warnings"]
    assert warnings[0].startswith("Flatpak host bridge unavailable")
    assert warnings[-1] == "System tools missing on the host: systemctl, journalctl"


def test_host_probe_error_is_translated(english: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(host, "_host_probe", lambda *_a, **_k: {"error": "process_not_found"})
    with pytest.raises(RuntimeError, match="Process 42 not found"):
        host.process_details(42)


def test_health_and_uptime_in_english(english: None, monkeypatch: pytest.MonkeyPatch) -> None:
    labels = [item["label"] for item in health.evaluate({})["items"]]
    assert "Disk N/A" in labels
    monkeypatch.setattr(monitoring.time, "time", lambda: 90000.0)
    assert monitoring.format_uptime(0) == "1d 01h 00m"


def test_exports_in_english(english: None) -> None:
    text = machine_sheet.to_text({})
    assert text.startswith("Host: ")
    assert not _ACCENTS.search(text)
    page = report.build_report_html({"system": {"hostname": "box"}})
    assert '<html lang="en">' in page
    assert not _ACCENTS.search(_BRAND.sub("", page))
    assert "© 2026 Mr-Aurevo —" in page


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_generated_scripts(lang: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(updater, "updates_dir", lambda: tmp_path)
    info = {
        "version": "9.9.9",
        "download_url": f"https://github.com/{updater.GEST_REPO}/releases/download/v9.9.9/{updater.FLATPAK_ASSET}",
    }
    previous = i18n.get_language()
    try:
        i18n.set_language(lang)
        scripts = {
            "check": packages.write_check_updates_script(),
            "apply": packages.write_apply_updates_script(),
        }
        for channel in ("flatpak", "native"):
            path = updater.write_update_script({**info, "channel": channel})
            scripts[channel] = path.rename(tmp_path / f"{channel}.sh")
        scripts["report"] = updater.write_check_report_script(info={**info, "channel": "flatpak"})
        for path in scripts.values():
            # Syntax check only: nothing is executed.
            subprocess.run(["bash", "-n", str(path)], check=True)
            text = path.read_text(encoding="utf-8")
            assert "{t(" not in text
            shown = _BRAND.sub("", re.sub(r"(?m)^\s*# .*$", "", text))
            assert bool(_ACCENTS.search(shown)) is (lang == "fr"), path.name
    finally:
        i18n.set_language(previous)


def test_legal_tabs_and_publisher_name() -> None:
    from ui_kit import chrome_config

    for name in ("rgpd", "cgu", "licenses"):
        assert (ROOT / "ui_kit" / "legal" / f"{name}.en.md").is_file()
        assert not _ACCENTS.search(_BRAND.sub("", chrome_config.legal_text(name, "en")))
        assert chrome_config.legal_text(name, "fr") != chrome_config.legal_text(name, "en")
        for lang in ("fr", "en"):
            text = chrome_config.legal_text(name, lang)
            # The data folder and the GitHub repository keep their name.
            shown = text.replace("~/.config/Mr-Aurevo-X/", "").replace("repos/Mr-Aurevo-X/", "")
            assert "Mr-Aurevo" in shown
            assert "Mr-Aurevo-X" not in shown
    for text in chrome_config.DONATE_MESSAGE.values():
        assert "Mr-Aurevo " in text
    for path in (ROOT / "core").glob("*.py"):
        assert "Mr-Aurevo-X — GPL" not in path.read_text(encoding="utf-8"), path.name
    metainfo = next((ROOT / "packaging" / "flatpak").glob("*.metainfo.xml")).read_text(encoding="utf-8")
    assert '<developer id="org.mraurevox">\n    <name>Mr-Aurevo</name>' in metainfo
