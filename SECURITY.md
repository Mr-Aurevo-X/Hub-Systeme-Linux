# Security policy — Hub Système (Linux)

## Supported versions

Only the latest release on <https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux/releases/latest>
receives security fixes. Please check that a problem still exists there before reporting it.

## Use the Flatpak

The official build is the Flatpak bundle `org.mraurevox.HubSysteme.flatpak` attached to each
release. It is the only published package. Running from a source checkout (`LANCER.sh`,
`install.sh`) is meant for development.

The app runs as your normal user. Actions that need administrator rights (ending another user's
process, systemd services, packages, cleaning system files, Snapper/Timeshift) go through
**pkexec**, so polkit asks for your password each time. In the Flatpak, these commands run on the
host through `flatpak-spawn --host`: the sandbox is not a security boundary for this app.

## Reporting a vulnerability

Please report security problems **privately**, never in a public issue, pull request or Discord
message:

1. Open <https://github.com/Mr-Aurevo-X/Hub-Systeme-Linux/security/advisories/new>
   (repository → **Security** tab → **Report a vulnerability**).
2. Describe the problem, the app version, your distribution and the steps to reproduce.
   A proof of concept helps, but please do not include other people's data.

What to expect: Hub Système is a free project maintained by one person in their spare time.
You will get an answer as soon as possible, usually within a few days. Fixes ship as a new
release, credited to you in the release notes if you wish. There is no bug bounty.

## Scope

Anything that lets someone else use the administrator rights the app requests is in scope, for
example:

- a crafted process name, unit name, package name, file name or journal line leading to command
  or option injection in a `pkexec` command;
- an action running as root on something other than what the user confirmed (another process,
  another snapshot, files outside the cleaned folders);
- the app opening a network port, or sending data other than what [`PRIVACY.md`](PRIVACY.md)
  describes;
- a tampered update response leading to commands other than the documented install commands.

Out of scope: problems that need an attacker who already runs code as root or as your user, the
intended effect of an admin feature the user confirmed and authorized in polkit, and fake
downloads from other sites.
