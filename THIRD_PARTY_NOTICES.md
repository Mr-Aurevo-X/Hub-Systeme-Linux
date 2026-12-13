# Third-party notices — Hub Système (Linux)

Hub Système is licensed under GPL-3.0-or-later (see `LICENSE`). It uses third-party components
that keep their own licenses. All of them are compatible with the GPL.

## Shipped inside the Flatpak bundle

| Component | Version | License | Source |
|---|---|---|---|
| psutil | `>=5.9,<8` (resolved at build time) | BSD-3-Clause | https://github.com/giampaolo/psutil |

## Provided by the Flatpak runtime (`org.gnome.Platform`, from Flathub)

Not shipped in the bundle; Flatpak installs the runtime separately.

| Component | License | Source |
|---|---|---|
| Python 3 and its standard library | PSF-2.0 | https://www.python.org |
| PyGObject | LGPL-2.1-or-later | https://gitlab.gnome.org/GNOME/pygobject |
| GTK 4 | LGPL-2.1-or-later | https://gitlab.gnome.org/GNOME/gtk |
| libadwaita | LGPL-2.1-or-later | https://gitlab.gnome.org/GNOME/libadwaita |
| GLib / GIO | LGPL-2.1-or-later | https://gitlab.gnome.org/GNOME/glib |
| OpenSSL 3 | Apache-2.0 | Used through Python for the HTTPS update check |
| Adwaita icon theme | LGPL-3.0 / CC-BY-SA-3.0 | Symbolic icons used in the interface |

When run from source, the same libraries come from your distribution's packages.

## Used on the host at runtime, not shipped

| Component | Notes |
|---|---|
| polkit (`pkexec`) | Administrator prompts |
| systemd (`systemctl`, `journalctl`, `loginctl`) | Services, timers, journal, sessions |
| `pacman` / `checkupdates` (pacman-contrib), `apt`, `dnf`, `flatpak`, `snap` | Package pages, if installed |
| `snapper`, `timeshift`, Btrfs Assistant | Snapshots, if installed |
| `smartctl` (smartmontools), `du`, `kill`, `renice` | Disk health, disk usage, processes |

Each keeps its own license.

## Own assets

The app icons (`packaging/flatpak/org.mraurevox.HubSysteme.svg`,
`packaging/flatpak/org.mraurevox.HubSysteme.png`) are Mr-Aurevo-X marks: see `TRADEMARK.md`.
The interface theme files (`ui_kit/tokens/`) are part of this project (GPL-3.0-or-later).
