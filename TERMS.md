# Terms of use — Hub Système (Linux)

Publisher: Mr-Aurevo-X · Product: Hub Système for Linux (repository Hub-Systeme-Linux)

These terms describe how Hub Système is provided. They do not restrict the rights the license
gives you.

## 1. License

Hub Système is free software under the GNU General Public License, version 3 or (at your option)
any later version (`GPL-3.0-or-later`, file `LICENSE`). You may use it for any purpose, study and
change it, and share it, changed or not, under the conditions of that license. Nothing in these
terms limits those rights.

Source code: <https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux>.
Official builds: the Flatpak bundles attached to the GitHub Releases of that repository.

The names "Mr-Aurevo-X" and "Hub Système" and the app icons are covered by `TRADEMARK.md`.

## 2. No warranty

Hub Système is provided **as is, without warranty** of any kind, to the extent permitted by
applicable law (sections 15 and 16 of the GPL).

This matters more than usual here. Several tools **end processes, change or delete data, or
change your system**, often with administrator rights through pkexec:

- Processes: ending processes and process trees (their unsaved work is lost), changing priority;
- Services, Startup and Timers: starting, stopping, enabling and disabling systemd units;
- Packages: uninstalling packages and updating all package managers;
- Cleaner: deleting caches, temporary files, rotated logs and old journal entries;
- Snapshots: creating, deleting and **restoring** Snapper or Timeshift snapshots;
- Sessions: ending user sessions;
- Tools: running your own plugin scripts.

The app asks for confirmation before these actions and shows what it is about to do, but it can
be wrong about what is safe on **your** system. Deleted data may not be recoverable. Before you
clean, uninstall, update or restore, **back up what matters and create a snapshot**. You decide
what to change; the publisher is not liable for data loss, a program that stops working, or a
system that needs repairing.

Mr-Aurevo-X is not responsible for modified versions distributed by others.

## 3. No updates guaranteed

There is no obligation to publish future versions, fixes or compatibility updates. The app has
no automatic updater: the optional version check (off by default) only shows the commands to
install a newer Flatpak bundle. You run them yourself.

## 4. Unsigned builds

The Flatpak bundles are not signed with a GPG key. Download them only from the GitHub Releases
of `Mr-Aurevo-X/Hub-Systeme-Linux`. When a release lists SHA-256 checksums, check your download
with `sha256sum`.

## 5. Donations

Donations are **voluntary**. They are **not** a license fee and do not buy support, updates or
any right. They cannot be refunded: crypto transactions are irreversible. Check the address
**and** the network before you send anything. Copy addresses from the app or the official page
<https://github.com/Mr-Aurevo-X#user-content-support>, never from a screenshot.

## 6. Issues and contributions

Issues are welcome (bugs, ideas). Pull requests are not accepted. Security problems: see
`SECURITY.md` (private reporting).

## 7. Governing law

Belgian law, subject to the mandatory consumer protection rules of your country.
