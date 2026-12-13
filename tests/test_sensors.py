# SPDX-License-Identifier: GPL-3.0-or-later
"""Temperatures: hwmon parsing on a fake sysfs and CPU / NVMe / board / GPU classification.

The fake tree mirrors a real desktop with no ``thermal_zone*`` at all, where
the first hwmon chip with a temperature is an NVMe drive (the CPU gauge used to
show the SSD temperature).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from core import health, host_probe, monitoring, sensors
from core import settings as app_settings


def _chip(root: Path, index: int, name: str, temps: dict[int, tuple[str | None, int]]) -> None:
    mon = root / "hwmon" / f"hwmon{index}"
    mon.mkdir(parents=True)
    (mon / "name").write_text(f"{name}\n", encoding="utf-8")
    for n, (label, milli) in temps.items():
        (mon / f"temp{n}_input").write_text(f"{milli}\n", encoding="utf-8")
        if label is not None:
            (mon / f"temp{n}_label").write_text(f"{label}\n", encoding="utf-8")


@pytest.fixture()
def desktop_sysfs(tmp_path: Path) -> Path:
    root = tmp_path / "class"
    (root / "thermal").mkdir(parents=True)
    (root / "thermal" / "cooling_device0").mkdir()  # no thermal_zone* on this machine
    _chip(root, 0, "ps_controller_battery_14:3a:9a:55:1a:21", {})
    _chip(root, 1, "nvme", {1: ("Composite", 43850), 2: ("Sensor 1", 43850)})
    _chip(root, 2, "k10temp", {1: ("Tctl", 62125), 3: ("Tccd1", 57500)})
    _chip(root, 3, "r8169_0_2500:00", {1: (None, 36500)})
    _chip(
        root,
        4,
        "nct6687",
        {1: ("AMD TSI Addr 98h", 62000), 2: ("Diode 0 (curr)", 39500), 3: ("Thermistor 15", 94500), 4: ("Thermistor 1", 0)},
    )
    _chip(root, 10, "nvme", {1: ("Composite", 38000)})
    return root


_NVIDIA = [{"vendor": "NVIDIA", "name": "NVIDIA GeForce RTX 4060", "temperature_c": 61.4}]


@pytest.mark.parametrize("reader", [host_probe._temps, monitoring._read_sys_temp_celsius])
def test_fake_sysfs_is_read_in_numeric_order_with_chip(reader: Any, desktop_sysfs: Path) -> None:
    temps = reader(desktop_sysfs)
    labels = [t["label"] for t in temps]
    assert labels[0] == "nvme/Composite"
    assert labels[-1] == "nvme/Composite"  # hwmon10 after hwmon4, not after hwmon1
    assert labels.index("k10temp/Tctl") < labels.index("nct6687/AMD TSI Addr 98h")
    assert {"chip": "r8169_0_2500:00", "label": "r8169_0_2500:00", "current": 36.5} in temps
    assert all(t["chip"] for t in temps)
    assert not any("ps_controller" in t["label"] for t in temps)


@pytest.mark.parametrize("reader", [host_probe._temps, monitoring._read_sys_temp_celsius])
def test_cpu_temp_is_k10temp_not_first_sensor(reader: Any, desktop_sysfs: Path) -> None:
    temps = reader(desktop_sysfs)
    assert temps[0]["label"].startswith("nvme")
    assert sensors.cpu_temp(temps) == 62.1


def test_summary_lists_cpu_nvme_board_gpu(desktop_sysfs: Path) -> None:
    rows = sensors.summary(host_probe._temps(desktop_sysfs), _NVIDIA)
    by_kind = [(r["kind"], r["value"]) for r in rows]
    assert by_kind == [
        ("cpu", 62.1),
        ("nvme", 43.9),
        ("nvme", 38.0),
        ("board", 39.5),  # nct6687 "Diode", not the 94.5 °C floating thermistor
        ("gpu", 61.4),
    ]
    assert rows[0]["source"] == "k10temp/Tctl"
    assert rows[2]["index"] == 2


def test_health_and_alerts_use_cpu_sensor(desktop_sysfs: Path) -> None:
    metrics = {"cpu": {"temperatures_c": host_probe._temps(desktop_sysfs)}}
    assert health._cpu_temp_c(metrics) == 62.1
    from core import i18n

    alerts = app_settings.evaluate_alerts(metrics, {"thresholds": {"temp_celsius": 60}})
    assert i18n.t("alert_temp", value="62") in alerts
    # 94.5 °C floating board thermistor must not raise the CPU temperature alert.
    assert app_settings.evaluate_alerts(metrics, {"thresholds": {"temp_celsius": 90}}) == []


def test_intel_coretemp_package() -> None:
    temps = [
        {"chip": "acpitz", "label": "acpitz", "current": 27.8},
        {"chip": "coretemp", "label": "coretemp/Core 0", "current": 48.0},
        {"chip": "coretemp", "label": "coretemp/Package id 0", "current": 51.0},
    ]
    assert sensors.cpu_temp(temps) == 51.0


def test_laptop_acpi_zone_only_and_unknown() -> None:
    assert sensors.cpu_temp([{"chip": "acpitz", "label": "acpitz", "current": 45.0}]) == 45.0
    assert sensors.cpu_temp([{"chip": "nvme", "label": "nvme/Composite", "current": 40.0}]) is None
    assert sensors.cpu_temp([]) is None


def test_label_without_chip_field_and_bogus_values() -> None:
    temps = [
        {"label": "k10temp/Tctl", "current": "bad"},
        {"label": "k10temp/Tccd1", "current": -5},
        {"label": "k10temp/Tdie", "current": 55.5},
    ]
    assert sensors.cpu_temp(temps) == 55.5
    assert sensors.summary([], [{"temperature_c": None}, {"temperature_c": 200}]) == []


def test_amdgpu_hwmon_used_when_no_nvidia_smi() -> None:
    rows = sensors.summary([{"chip": "amdgpu", "label": "amdgpu/edge", "current": 50.0}], [])
    assert rows == [{"kind": "gpu", "source": "amdgpu/edge", "value": 50.0, "index": 1}]


def test_psutil_labels_carry_the_chip(monkeypatch: pytest.MonkeyPatch) -> None:
    class Entry:
        def __init__(self, label: str, current: float) -> None:
            self.label, self.current = label, current

    monkeypatch.setattr(
        monitoring.psutil,
        "sensors_temperatures",
        lambda fahrenheit=False: {"nvme": [Entry("Composite", 44.0)], "k10temp": [Entry("Tctl", 60.0)], "r8169_0": [Entry("", 37.0)]},
    )
    temps = monitoring._cpu_temperatures()
    assert [t["label"] for t in temps] == ["nvme/Composite", "k10temp/Tctl", "r8169_0"]
    assert sensors.cpu_temp(temps) == 60.0


def test_nvidia_smi_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    out = "NVIDIA GeForce RTX 4060, 8, 4, 2267, 8188, 61\n"
    monkeypatch.setattr(
        host_probe.subprocess,
        "run",
        lambda cmd, **_kw: subprocess.CompletedProcess(cmd, 0, stdout=out, stderr=""),
    )
    gpus = host_probe._nvidia()
    assert gpus and gpus[0]["temperature_c"] == 61.0 and gpus[0]["name"] == "NVIDIA GeForce RTX 4060"


def test_nvidia_smi_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_a: Any, **_k: Any) -> None:
        raise FileNotFoundError("nvidia-smi")

    monkeypatch.setattr(host_probe.subprocess, "run", boom)
    assert host_probe._nvidia() is None
