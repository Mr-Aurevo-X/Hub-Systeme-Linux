#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the GTK window then quit. Needs a display (xvfb-run on CI)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from main import HubSystemeApp  # noqa: E402
from gi.repository import GLib  # noqa: E402


def main() -> int:
    app = HubSystemeApp()
    shown: list[bool] = []

    def stop() -> bool:
        # An exception in do_activate leaves no window and still exits with 0.
        shown.append(any(window.get_mapped() for window in app.get_windows()))
        app.quit()
        return False

    GLib.timeout_add(1500, stop)
    code = int(app.run([]))
    if not any(shown):
        print("ERROR: no window on screen", file=sys.stderr)
        return 1
    return code


if __name__ == "__main__":
    raise SystemExit(main())
