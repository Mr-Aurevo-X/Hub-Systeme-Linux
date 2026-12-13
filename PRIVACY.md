# Privacy — Hub Système (Linux)

Publisher: Mr-Aurevo-X · Product: Hub Système for Linux (repository Hub-Systeme-Linux)

Hub Système runs on your computer. It has no account, no analytics, no telemetry and no crash
reporting. The publisher (Mr-Aurevo-X) runs no server and receives no data from the app.

## 1. Network connections made by the app

By default, the app makes **no** outbound connection on its own.

| When | Host | What is sent |
|---|---|---|
| When the window opens, **only if** "Check on startup" is ticked in Preferences (it is **off by default**), or when you click "Check for updates" | `api.github.com` | HTTPS `GET /repos/Mr-Aurevo-X/Hub-Systeme-Linux/releases/latest` (and `releases?per_page=5` if needed). GitHub sees your IP address, a `User-Agent: HubSysteme/<version>` header and standard HTTPS headers. Nothing about your computer, files or settings is sent. [GitHub's privacy statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement) applies. The check runs in the background with a 15-second timeout. |

When a newer version exists, the app only shows commands to copy and paste. It downloads and
installs nothing by itself.

To show your local IP address, the Dashboard asks the kernel which route it would use to reach
`1.1.1.1` (a UDP socket that is "connected" but never sends anything). No packet leaves your
computer for this.

## 2. Links you choose to open

These open in your default browser, only when you click them: `discord.com` (the optional
Discord button in the Support tab). The crypto donation tab only copies an address to your
clipboard. Nothing is sent.

## 3. Things the app does not control

- **Your package managers.** "Check for updates" and "Update all" in the Packages page run your
  distribution's tools (`checkupdates`/`pacman`, `apt`, `dnf`, `flatpak`, `snap`), which contact
  their own mirrors and remotes under their own configuration.
- **Programs it starts.** `pkexec`/polkit, `systemctl`, `journalctl`, `snapper`, `timeshift`,
  Btrfs Assistant and the terminal window run as their own programs.
- **Flatpak.** Installing the bundle downloads the GNOME runtime from Flathub, through Flatpak.

## 4. Data stored on your computer

| Path (Flatpak) | Path (run from source) | Content |
|---|---|---|
| `~/.var/app/org.mraurevox.HubSysteme/config/Mr-Aurevo-X/hubs/systeme/` | `~/.config/Mr-Aurevo-X/hubs/systeme/` | `settings.json`: language, alert thresholds and alert history, update-check choice, saved journal filters, sidebar state, last page |
| `~/.var/app/org.mraurevox.HubSysteme/data/hub-systeme/` | `~/.local/share/hub-systeme/` | `updates/` (generated terminal scripts for package and app updates), `plugins/` (your own scripts), `launch.log` (source launcher only) |
| `~/Documents/hub-systeme-*.html`, `.json`, `.csv` | same | Only when you export a health report or the machine sheet |

On first launch, settings from older versions (`~/.config/hub-systeme/`,
`~/.config/gest-linux-pro/`) are copied once into the folder above; the old folders are not
changed.

## 5. Deleting everything

1. Uninstall: `flatpak uninstall --user org.mraurevox.HubSysteme` (add `--delete-data` to also
   remove `~/.var/app/org.mraurevox.HubSysteme/`).
2. From source: delete `~/.config/Mr-Aurevo-X/hubs/systeme/` and `~/.local/share/hub-systeme/`
   (or run `uninstall.sh`).
3. Delete any exports you made in `~/Documents`.

Because the publisher holds no data about you, there is nothing to request or erase on the
publisher's side.

## 6. Contact

Questions: open an issue on <https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux/issues>.
Security problems: see [`SECURITY.md`](SECURITY.md) (private reporting).
