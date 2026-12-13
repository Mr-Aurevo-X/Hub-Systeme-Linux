# SPDX-License-Identifier: GPL-3.0-or-later
"""Classify temperature readings (hwmon / thermal / nvidia-smi) by component.

Read-only and pure: callers pass the readings collected by ``core.monitoring``
(native) or ``core.host_probe`` (Flatpak). Each reading is a dict with
``current`` and either ``chip`` + ``label`` or a ``"chip/label"`` label.

The CPU temperature used for the gauge, the health score and the alerts must
come from a CPU sensor (k10temp, coretemp, ...), never from "the first sensor
found": on many desktops that is an NVMe drive or a network card.
"""

from __future__ import annotations

from typing import Any

# hwmon "name" values, matched as prefixes.
CPU_CHIPS = ("k10temp", "zenpower", "coretemp", "cpu_thermal", "x86_pkg_temp", "soc_thermal", "cpu-thermal")
CPU_LABELS = ("tctl", "tdie", "package id 0", "package", "cpu", "core 0")
NVME_CHIPS = ("nvme",)
BOARD_CHIPS = ("nct", "it8", "it87", "w83", "f71", "asus", "gigabyte_wmi", "dell_smm", "thinkpad")
BOARD_LABELS = ("systin", "system", "motherboard", "mainboard", "mb", "pch", "chipset", "diode")
GPU_CHIPS = ("amdgpu", "nouveau", "radeon", "i915", "xe")
ACPI_CHIPS = ("acpitz",)

MIN_PLAUSIBLE_C = 1.0
MAX_PLAUSIBLE_C = 125.0


def split(item: dict[str, Any]) -> tuple[str, str, float] | None:
    """Return ``(chip, label, celsius)`` or ``None`` if the value is unusable."""
    try:
        value = float(item.get("current"))
    except (TypeError, ValueError):
        return None
    if not (MIN_PLAUSIBLE_C <= value < MAX_PLAUSIBLE_C):
        return None
    chip = str(item.get("chip") or "").strip()
    label = str(item.get("label") or "").strip()
    if not chip and "/" in label:
        chip, label = label.split("/", 1)
    elif chip and label.startswith(f"{chip}/"):
        label = label[len(chip) + 1 :]
    return chip.lower(), label, value


def _matches(name: str, prefixes: tuple[str, ...]) -> bool:
    return any(name.startswith(p) for p in prefixes)


def _pick(rows: list[tuple[str, str, float]], chips: tuple[str, ...], labels: tuple[str, ...]) -> tuple[str, str, float] | None:
    candidates = [r for r in rows if _matches(r[0], chips)]
    if not candidates:
        return None
    for wanted in labels:
        for row in candidates:
            if row[1].lower() == wanted or row[1].lower().startswith(wanted):
                return row
    return candidates[0]


def _rows(temps: list[dict[str, Any]] | None) -> list[tuple[str, str, float]]:
    out: list[tuple[str, str, float]] = []
    for item in temps or []:
        if isinstance(item, dict):
            row = split(item)
            if row is not None:
                out.append(row)
    return out


def cpu_temp(temps: list[dict[str, Any]] | None) -> float | None:
    """CPU temperature from a CPU sensor; ACPI zone as last resort; else None."""
    rows = _rows(temps)
    row = _pick(rows, CPU_CHIPS, CPU_LABELS) or _pick(rows, ACPI_CHIPS, ())
    return round(row[2], 1) if row else None


def cpu_temp_from_metrics(metrics: dict[str, Any]) -> float | None:
    return cpu_temp(((metrics.get("cpu") or {}).get("temperatures_c")) or [])


def summary(temps: list[dict[str, Any]] | None, gpu_devices: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """One line per component: cpu, nvme (each drive), board, gpu (each card)."""
    rows = _rows(temps)
    out: list[dict[str, Any]] = []
    cpu = _pick(rows, CPU_CHIPS, CPU_LABELS)
    if cpu:
        out.append({"kind": "cpu", "source": f"{cpu[0]}/{cpu[1]}", "value": round(cpu[2], 1)})
    # One NVMe chip per drive; its "Composite" sensor is the drive temperature.
    seen_nvme = 0
    nvme_rows = [r for r in rows if _matches(r[0], NVME_CHIPS)]
    composite = [r for r in nvme_rows if r[1].lower() == "composite"] or nvme_rows[:1]
    for row in composite:
        seen_nvme += 1
        out.append({"kind": "nvme", "source": f"{row[0]}/{row[1]}", "value": round(row[2], 1), "index": seen_nvme})
    board = _pick(rows, BOARD_CHIPS, BOARD_LABELS) or _pick(rows, ACPI_CHIPS, ())
    if board:
        out.append({"kind": "board", "source": f"{board[0]}/{board[1]}", "value": round(board[2], 1)})
    gpu_count = 0
    for dev in gpu_devices or []:
        try:
            value = float(dev.get("temperature_c"))
        except (TypeError, ValueError):
            continue
        if MIN_PLAUSIBLE_C <= value < MAX_PLAUSIBLE_C:
            gpu_count += 1
            name = str(dev.get("name") or dev.get("vendor") or "GPU")
            out.append({"kind": "gpu", "source": name, "value": round(value, 1), "index": gpu_count})
    if gpu_count == 0:
        gpu = _pick(rows, GPU_CHIPS, ("edge", "junction", "temp1"))
        if gpu:
            out.append({"kind": "gpu", "source": f"{gpu[0]}/{gpu[1]}", "value": round(gpu[2], 1), "index": 1})
    return out
