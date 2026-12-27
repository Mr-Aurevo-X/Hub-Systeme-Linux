# Changelog

## 1.1.7 — 2026-12-27

- The interface and the legal texts are now complete in English.
- The dashboard fits the window even with long paths.
- The title bar shows the app name and its version. The author is displayed as Mr-Aurevo.
- The update button uses an icon that every theme has.
- Update check: keeps working after the repository moves from `Mr-Aurevo-X` to `MrAurevo`. Links under these two owners only are accepted, and the redirect GitHub sends after the move is followed.
- Theme: chrome button and scrollbar colours also work on GTK older than 4.16 (Ubuntu 24.04).
- Removed the old tarball update channel and its packaging files: the app never used them and their repository no longer exists.

## 1.1.6 — 2026-12-13

Audit release. Flatpak only (GNOME 51 runtime).

- Flatpak: GNOME 51 runtime; full session/system bus access removed (host access stays via `flatpak-spawn --host` and polkit).
- Privacy: the GitHub update check is off by default (opt-in in Preferences). It queries only this repository's `releases/latest`.
- Processes: refuse to signal PID 1 or the app itself, accept only known signals, ask for root only when the kernel says "permission denied".
- Packages: checking for updates no longer runs `pacman -Sy` (no Arch partial upgrade); uses `checkupdates` when available.
- Snapper: rollback stops when the polkit prompt is cancelled.
- Security: reject option-like unit/session ids and unsafe release URLs; shell-quote update commands.
- Sensors: CPU temperature read from the CPU sensor (not the first hwmon); NVMe, motherboard and GPU (`nvidia-smi`) temperatures in the dashboard.
- UI: no more dotted trails in the sidebar after folding a group on GTK 4.24.
- Licence: GPL-3.0-or-later with NOTICE, PRIVACY, SECURITY, TERMS, THIRD_PARTY_NOTICES, TRADEMARK; README in English.
- Packaging: `install.sh` fallback copies `ui_kit`; repo links fixed.

## 1.1.5 — 2026-09-20

- Support: Discord + crypto (Support tab). PayPal/Revolut removed.
