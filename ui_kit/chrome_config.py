# SPDX-License-Identifier: GPL-3.0-or-later
"""Chrome Uni-UI — Hub Système."""

from __future__ import annotations

from pathlib import Path

from ui_kit.donation_urls import DONATE_DISCORD

_REPO_ROOT = Path(__file__).resolve().parents[1]


def _read_version() -> str:
    path = _REPO_ROOT / "VERSION"
    if path.is_file():
        text = path.read_text(encoding="utf-8").strip()
        if text:
            return text
    return "1.0.0"


APP_NAME = "Hub Système"
APP_VERSION = _read_version()
CONFIG_APP_ID = "hub-systeme"
UI_LANGUAGE = "fr"

DONATE_URLS = {
    "discord": DONATE_DISCORD,
}

DONATE_MESSAGE = {
    "fr": (
        "Les apps publiques Mr-Aurevo sont et resteront gratuites.\n\n"
        "Soutien optionnel : Discord ou adresses crypto (copier-coller). "
        "100 % optionnel. L'application ne suit pas les dons."
    ),
    "en": (
        "Mr-Aurevo public apps are and will stay free.\n\n"
        "Optional support: Discord or crypto addresses (copy-paste). "
        "never required. The app does not track donations."
    ),
}

_KIT_ROOT = Path(__file__).resolve().parent
_LEGAL_DIR = _KIT_ROOT / "legal"


_LEGAL_FALLBACK = {
    "rgpd": {
        "fr": "Données 100 % locales — ~/.config/Mr-Aurevo-X/hubs/systeme/",
        "en": "Data stays 100% local — ~/.config/Mr-Aurevo-X/hubs/systeme/",
    },
    "cgu": {
        "fr": "Usage local. Pas de mise à jour automatique.",
        "en": "Local use. No automatic update.",
    },
    "licenses": {
        "fr": "Hub Système — GNU GPL-3.0-or-later © 2026 Mr-Aurevo.",
        "en": "Hub Système — GNU GPL-3.0-or-later © 2026 Mr-Aurevo.",
    },
}


def legal_text(name: str, lang: str) -> str:
    """Legal tab text: ``<name>.md`` in French, ``<name>.en.md`` in English."""
    code = "en" if lang == "en" else "fr"
    path = _LEGAL_DIR / (f"{name}.en.md" if code == "en" else f"{name}.md")
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return _LEGAL_FALLBACK[name][code]


def app_line() -> str:
    return f"{APP_NAME} {APP_VERSION}".strip()
