# Hub Système (Linux)

One GTK 4 window to look after a Linux system: health, processes, services, packages, disks, logs and snapshots.

[![Latest release](https://img.shields.io/github/v/release/MrAurevo/Hub-Systeme-Linux?style=flat-square&label=&color=e53935)](https://github.com/MrAurevo/Hub-Systeme-Linux/releases/latest)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue?style=flat-square)](LICENSE)
![Platform: Linux (Flatpak)](https://img.shields.io/badge/platform-Linux%20(Flatpak)-informational?style=flat-square)

> **Work in progress.** The app is still in development.

> **No warranty.** Ending processes, stopping services, uninstalling packages, cleaning files and
> restoring snapshots change your system, often with administrator rights (pkexec). They come
> **without any warranty** and a change may not be undoable. Back up your files or create a
> snapshot first. The app asks for confirmation before every such action. See [TERMS.md](TERMS.md).

This is the Linux hub. The Windows hub (PC Command | System) is a separate app:
[MrAurevo/Hub-Systeme](https://github.com/MrAurevo/Hub-Systeme).

![Hub Système: dashboard page](docs/screenshots/dashboard.png)

*Dashboard page. Example screenshot: all the data shown is made up, nothing in it is real.*

![Hub Système: processes page](docs/screenshots/processes.png)

*Processes page. Example screenshot: all the data shown is made up, nothing in it is real.*

## Features

- **Dashboard**: health score, alert history, uptime, load, battery, snapshot and SMART status, live CPU / RAM / disk / temperature gauges.
- **Machine sheet**: system, kernel, CPU, memory, GPU and storage, with JSON / CSV export.
- **Processes**: sort by CPU, RAM or name, process tree, change priority, end a process or a whole process tree.
- **Services, Startup, Timers**: systemd services, user units and timers: start, stop, restart, enable, disable.
- **Packages**: pacman, APT, DNF, Flatpak and Snap in one list, orphans, update check and "update all" with a live log.
- **Cleaner**: caches, temporary files, rotated logs and old journal entries, with sizes shown before anything is deleted.
- **Disk usage**: largest folders under a path.
- **Journal**: systemd journal with priority filters, search, live follow, saved filters, export and an admin view.
- **Snapshots**: Snapper or Timeshift: list, create, delete, restore.
- **Sessions** and **Tools** (HTML health report, your own plugin scripts).
- Every action that changes the system asks for confirmation first; admin actions go through polkit (pkexec).
- French and English interface, chosen in the app.
- No account, no telemetry.

## Install (Flatpak)

The Flatpak bundle attached to each [release](https://github.com/MrAurevo/Hub-Systeme-Linux/releases/latest) is the only published package. You need [Flatpak](https://flatpak.org/setup/) with the Flathub remote; the GNOME runtime is installed automatically on the first `flatpak install`.

```bash
rm -f org.mraurevox.HubSysteme.flatpak
wget --no-continue -O org.mraurevox.HubSysteme.flatpak \
  https://github.com/MrAurevo/Hub-Systeme-Linux/releases/download/v1.1.7/org.mraurevox.HubSysteme.flatpak
flatpak install --user -y --reinstall ./org.mraurevox.HubSysteme.flatpak
wget --no-continue -O INSTALLER-RACCOURCI-FLATPAK.sh \
  https://github.com/MrAurevo/Hub-Systeme-Linux/releases/download/v1.1.7/INSTALLER-RACCOURCI-FLATPAK.sh
bash ./INSTALLER-RACCOURCI-FLATPAK.sh
flatpak run org.mraurevox.HubSysteme
```

The second script only adds a menu shortcut. Uninstall with
`flatpak uninstall --user org.mraurevox.HubSysteme`.

The app is not on Flathub. The bundle is not GPG-signed: download it only from this repository's releases.

**Why the sandbox is open.** A system hub has to see and act on the host. The Flatpak runs host
commands (`systemctl`, `journalctl`, package managers, `pkexec`) through `flatpak-spawn --host`,
so it needs `--talk-name=org.freedesktop.Flatpak`. The sandbox therefore does not protect your
system from the app; polkit asks for your password before every admin action.

## Privacy

- Local-first: no telemetry, no account, no analytics.
- By default the app makes **no** network request on its own. The version check (`api.github.com`, read-only) is **off by default**: tick "Check on startup" in Preferences, or click "Check for updates". It only shows the commands to install a newer bundle.
- Package update checks run your distribution's tools, which contact their own mirrors.
- Settings live in `~/.var/app/org.mraurevox.HubSysteme/` (Flatpak) or `~/.config/Mr-Aurevo-X/hubs/systeme/` (from source).

Details: [PRIVACY.md](PRIVACY.md).

## Build from source

For development only. You need Python 3.10+, PyGObject, GTK 4, libadwaita and psutil from your distribution.

```bash
bash LANCER.sh                       # run from the source tree
bash packaging/build-flatpak.sh      # build dist/org.mraurevox.HubSysteme.flatpak
python3 -m pytest tests              # run the tests
```

`build-flatpak.sh` needs `flatpak-builder` and installs the GNOME runtime and SDK from Flathub for your user if they are missing.

## Support the project

If the hub saves you time, you can support the author: https://mraurevo.com/#support. Donations are voluntary, not a license fee, and buy no support, update or right; see [TERMS.md](TERMS.md).

## Security

Please report vulnerabilities privately: see [SECURITY.md](SECURITY.md).

## Contributing

Issues are welcome (bugs, ideas); pull requests are not accepted.

## Disclaimer

> [!IMPORTANT]
> **Provided as is, without warranty of any kind.** You use it at your own risk. To the extent permitted by law, the author is not liable for any damage or loss of data.
>
> **The only official downloads are the [releases of this repository](https://github.com/MrAurevo/Hub-Systeme-Linux/releases).** The author is not responsible for copies, modified versions or downloads offered anywhere else.

## License

Hub Système is free software under the GNU General Public License, version 3 or later: GPL-3.0-or-later, see [LICENSE](LICENSE) (unofficial French summary: [LICENSE.fr.md](LICENSE.fr.md)). Third-party components are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); names and logos in [TRADEMARK.md](TRADEMARK.md). Terms of use: [TERMS.md](TERMS.md). French legal summary: [LEGAL.md](LEGAL.md).

---

https://mraurevo.com
