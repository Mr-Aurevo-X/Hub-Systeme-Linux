# SPDX-License-Identifier: GPL-3.0-or-later
"""Critical-path tests added by the Linux audit.

Covers: process kill (real child process), Flatpak kill escalation, package
uninstall / update argv (pacman, flatpak), journald reading, du parsing,
snapper rollback on pkexec cancel, updater URL hardening, identifier validators.
No test runs pkexec, touches packages or signals a process it did not start.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from core import (
    autostart,
    disk_usage,
    host,
    logs,
    packages,
    process,
    services,
    sessions,
    snapper,
    timers,
    updater,
)

_ROOT = Path(__file__).resolve().parents[1]


def _cp(cmd: list[str], rc: int = 0, out: str = "", err: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(cmd, rc, stdout=out, stderr=err)


# --- process kill ------------------------------------------------------------


def test_kill_process_terminates_own_child() -> None:
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        process.kill_process(child.pid, "TERM")
        assert child.wait(timeout=10) == -signal.SIGTERM
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()


def test_kill_process_sigkill_by_number() -> None:
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        process.kill_process(child.pid, signal.SIGKILL)
        assert child.wait(timeout=10) == -signal.SIGKILL
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()


@pytest.mark.parametrize("pid", [0, -1, 1, True])
def test_kill_process_rejects_dangerous_pids(pid: Any) -> None:
    with pytest.raises(process.ProcessError):
        process.kill_process(pid)


def test_kill_process_refuses_self() -> None:
    # Before the audit fix this sent SIGTERM to the test runner itself.
    with pytest.raises(process.ProcessError):
        process.kill_process(os.getpid())


@pytest.mark.parametrize("sig", ["STOP", "SIGUSR1", 19, 64])
def test_kill_process_rejects_unknown_signals(sig: Any) -> None:
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        with pytest.raises(process.ProcessError):
            process.kill_process(child.pid, sig)
    finally:
        child.kill()
        child.wait()


def test_kill_process_missing_pid_is_clean_error() -> None:
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    time.sleep(0.05)
    with pytest.raises(process.ProcessError):
        process.kill_process(child.pid)


def test_renice_rejects_pid1() -> None:
    with pytest.raises(process.ProcessError):
        process.renice_process(1, 5)


# --- Flatpak host kill: escalate only on EPERM --------------------------------


def _fake_host(monkeypatch: pytest.MonkeyPatch, first: subprocess.CompletedProcess[str]) -> list[list[str]]:
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], *_a: Any, **_kw: Any) -> subprocess.CompletedProcess[str]:
        calls.append(list(cmd))
        return first if len(calls) == 1 else _cp(cmd)

    monkeypatch.setattr(host, "run", fake_run)
    monkeypatch.setattr(host, "which", lambda _n: "/usr/bin/pkexec")
    return calls


def test_host_kill_does_not_escalate_when_process_is_gone(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _fake_host(monkeypatch, _cp([], 1, err="kill: (4242): No such process"))
    with pytest.raises(RuntimeError, match="No such process"):
        host.kill_process(4242, 15)
    assert len(calls) == 1
    assert calls[0] == ["env", "LC_ALL=C", "kill", "-15", "4242"]


def test_host_kill_escalates_on_eperm(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _fake_host(monkeypatch, _cp([], 1, err="kill: (4242): Operation not permitted"))
    host.kill_process(4242, 9)
    assert calls[1] == ["pkexec", "kill", "-9", "4242"]


def test_host_kill_refuses_pid1(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _fake_host(monkeypatch, _cp([], 0))
    with pytest.raises(RuntimeError):
        host.kill_process(1, 9)
    assert calls == []


# --- packages: uninstall / update argv ---------------------------------------


def _capture_pkg_run(monkeypatch: pytest.MonkeyPatch, out: str = "") -> list[list[str]]:
    calls: list[list[str]] = []
    monkeypatch.setattr(packages.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(
        packages, "_run", lambda cmd, **_kw: calls.append(list(cmd)) or _cp(cmd, 0, out)
    )
    return calls


def test_uninstall_pacman_argv(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _capture_pkg_run(monkeypatch)
    packages.uninstall_package("pacman", " htop ")
    assert calls == [["pkexec", "pacman", "-R", "--noconfirm", "htop"]]


def test_uninstall_flatpak_argv_has_no_pkexec(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _capture_pkg_run(monkeypatch)
    packages.uninstall_package("flatpak", "org.gnome.Calculator")
    assert calls == [["flatpak", "uninstall", "-y", "org.gnome.Calculator"]]


@pytest.mark.parametrize("bad", ["--dbpath=/tmp", "-Rns", "a b", "x;id", "$(id)", ""])
def test_uninstall_rejects_option_or_shell_ids(monkeypatch: pytest.MonkeyPatch, bad: str) -> None:
    calls = _capture_pkg_run(monkeypatch)
    with pytest.raises(packages.PackageError):
        packages.uninstall_package("pacman", bad)
    assert calls == []


def test_uninstall_unknown_manager(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _capture_pkg_run(monkeypatch)
    with pytest.raises(packages.PackageError):
        packages.uninstall_package("yay", "htop")
    assert calls == []


def test_uninstall_failure_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(packages.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(packages, "_run", lambda cmd, **_kw: _cp(cmd, 1, err="error: target not found: htopx"))
    with pytest.raises(packages.PackageError, match="target not found"):
        packages.uninstall_package("pacman", "htopx")


def test_pacman_update_check_never_syncs_live_db(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _capture_pkg_run(monkeypatch, out="linux 6.1-1 -> 6.2-1\nmesa 1-1 -> 2-1\n")
    monkeypatch.setattr(packages, "available_managers", lambda: {"pacman": True})
    result = packages.check_updates()
    assert all("-Sy" not in c for c in calls), calls
    assert ["checkupdates"] in calls
    assert result["pacman"] == ["linux", "mesa"]


# --- journald ----------------------------------------------------------------


def test_read_journal_user_path_and_cleanup(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    out = (
        "-- Journal begins at Mon 2026-01-01 --\n"
        "2026-12-13T10:00:00+0100 host sshd[1]: Accepted key\n"
        "Hint: You are currently not seeing messages from other users and the system.\n"
        "2026-12-13T10:00:01+0100 host kernel: usb reset\n"
    )
    monkeypatch.setattr(logs.shutil, "which", lambda _n: "/usr/bin/journalctl")
    monkeypatch.setattr(
        logs, "_run_journalctl", lambda cmd, **_kw: calls.append(list(cmd)) or _cp(cmd, 0, out)
    )
    data = logs.read_journal(lines=99999, priority="err", grep="USB")
    assert calls[0][:3] == ["journalctl", "-n", "2000"]  # clamped
    assert "pkexec" not in calls[0]
    assert data["ok"] is True
    assert data["text"] == "2026-12-13T10:00:01+0100 host kernel: usb reset\n"
    assert data["needs_elevation"] is True  # the Hint line was detected


def test_read_journal_denied_asks_for_elevation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(logs.shutil, "which", lambda _n: "/usr/bin/journalctl")
    monkeypatch.setattr(
        logs,
        "_run_journalctl",
        lambda cmd, **_kw: _cp(cmd, 1, "", "No journal files were opened due to insufficient permissions."),
    )
    data = logs.read_journal()
    assert data["ok"] is False and data["needs_elevation"] is True


def test_read_journal_privileged_uses_pkexec_system(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(logs.shutil, "which", lambda _n: "/usr/bin/x")
    monkeypatch.setattr(
        logs, "_run_journalctl", lambda cmd, **_kw: calls.append(list(cmd)) or _cp(cmd, 0, "line\n")
    )
    logs.read_journal(privileged=True)
    assert calls[0][0] == "pkexec" and calls[0][-1] == "--system"


# --- disks (du parsing) --------------------------------------------------------


def test_scan_top_parses_and_sorts_du(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    out = f"10\t{tmp_path}/a\nbogus line\n300\t{tmp_path}/b\nNaN\t{tmp_path}/c\n310\t{tmp_path}\n"
    calls: list[list[str]] = []
    monkeypatch.setattr(disk_usage.shutil, "which", lambda _n: "/usr/bin/du")
    monkeypatch.setattr(disk_usage, "_run", lambda cmd, **_kw: calls.append(list(cmd)) or _cp(cmd, 1, out))
    rows = disk_usage.scan_top(str(tmp_path), limit=2)
    assert calls[0] == ["du", "-x", "-B1", "--max-depth=1", str(tmp_path.resolve())]
    assert rows == [{"path": str(tmp_path), "bytes": 310}, {"path": f"{tmp_path}/b", "bytes": 300}]


def test_scan_top_real_du(tmp_path: Path) -> None:
    (tmp_path / "big").mkdir()
    (tmp_path / "big" / "f").write_bytes(b"x" * 200_000)
    rows = disk_usage.scan_top(str(tmp_path))
    by_path = {r["path"]: r["bytes"] for r in rows}
    assert by_path[str(tmp_path)] >= by_path[str(tmp_path / "big")]
    assert any(r["path"].endswith("/big") and r["bytes"] >= 200_000 for r in rows)


@pytest.mark.parametrize("bad", ["/tmp; rm -rf ~", "$(id)", "/nonexistent-audit-path"])
def test_scan_path_validation(bad: str) -> None:
    with pytest.raises(disk_usage.DiskUsageError):
        disk_usage.validate_scan_path(bad)


# --- snapper rollback ----------------------------------------------------------


def test_rollback_stops_when_pkexec_is_cancelled(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(snapper, "is_available", lambda: True)
    monkeypatch.setattr(
        snapper.executil,
        "run_pkexec",
        lambda args, **_kw: calls.append(list(args)) or _cp(args, 126, "", "Request dismissed"),
    )
    with pytest.raises(snapper.SnapperError):
        snapper.rollback_snapshot("root", 12)
    assert len(calls) == 1 and "undochange" not in calls[0]


def test_rollback_falls_back_to_undochange_when_unsupported(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(snapper, "is_available", lambda: True)

    def fake(args: list[str], **_kw: Any) -> subprocess.CompletedProcess[str]:
        calls.append(list(args))
        return _cp(args, 1 if "rollback" in args else 0)

    monkeypatch.setattr(snapper.executil, "run_pkexec", fake)
    assert snapper.rollback_snapshot("root", 12)["ok"] is True
    assert calls[1] == ["snapper", "-c", "root", "undochange", "12..0"]


# --- updater copy-paste commands ----------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux/releases/download/v1/x.flatpak;id",
        "https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux/releases/download/v1/$(id)",
        "https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux/../../evil/x",
        "https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux/releases/a b",
        "https://evil.example/Mr-Aurevo-X/Hub-Systeme-Linux/x",
    ],
)
def test_updater_rejects_unsafe_urls(url: str) -> None:
    with pytest.raises(updater.UpdateError):
        updater._require_allowed_url(url, kind="download")


def test_install_block_quotes_urls_and_sanitizes_asset() -> None:
    text = updater.flatpak_install_block({"version": "1.2.3", "asset_name": "x;id.flatpak"})
    assert "x;id" not in text
    assert "'https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux/releases/download/v1.2.3/" in text


def test_install_block_refuses_tampered_url() -> None:
    with pytest.raises(updater.UpdateError):
        updater.flatpak_install_block(
            {"version": "1.2.3", "download_url": "https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux/$(id)"}
        )


# --- identifiers passed to pkexec ---------------------------------------------


@pytest.mark.parametrize("bad", ["--root=/tmp", "-x.service", "-H"])
def test_unit_and_session_ids_reject_leading_dash(bad: str) -> None:
    with pytest.raises(services.ServiceError):
        services.validate_unit_name(bad)
    assert not timers.UNIT_NAME_RE.match(bad)
    assert not autostart.UNIT_RE.match(bad)
    with pytest.raises(Exception):
        sessions.validate_session_id(bad)


def test_escaped_unit_names_still_accepted() -> None:
    assert services.validate_unit_name(r"app-arch\x2dupdate") == r"app-arch\x2dupdate.service"
    assert sessions.validate_session_id("c2") == "c2"


# --- packaging ----------------------------------------------------------------


def test_install_fallback_copies_ui_kit() -> None:
    text = (_ROOT / "install.sh").read_text(encoding="utf-8")
    block = text.split("for item in", 1)[1].split("; do", 1)[0]
    for needed in ("main.py", "core", "ui", "ui_kit", "VERSION"):
        assert needed in block.split(), needed
    assert "pacman -Sy " not in text
    assert "Mr-Aurevo-X/Hub-Systeme/" not in text


def test_manifest_lists_ui_kit() -> None:
    assert "ui_kit/" in (_ROOT / "MANIFEST").read_text(encoding="utf-8").split()


def test_flatpak_manifest_has_no_full_bus_access() -> None:
    text = (_ROOT / "packaging/flatpak/org.mraurevox.HubSysteme.yml").read_text(encoding="utf-8")
    assert "--socket=session-bus" not in text
    assert "--socket=system-bus" not in text


def test_sidebar_css_forces_repaint_of_folded_groups() -> None:
    """Transparent sidebar rows leave dotted trails after a fold/unfold on GTK 4.24.

    The theme must give idle headers/rows (ui/nav.py classes) a near-invisible
    background, and GTK must parse the whole stylesheet without errors.
    """
    from ui_kit import theme

    css = theme.build_css(theme.merge_colors(theme.load_preset(theme.default_preset_id()), {}))
    assert ".nav-sidebar-root .nav-group-header:not(:hover):not(:active)" in css
    assert ".nav-sidebar-root .nav-subitem row:not(:hover)" in css
    assert "rgba(0, 0, 0, 0.01)" in css

    gi = pytest.importorskip("gi")
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk

    errors: list[str] = []
    provider = Gtk.CssProvider()
    provider.connect("parsing-error", lambda _p, _s, err: errors.append(err.message))
    provider.load_from_string(css)
    assert errors == []
