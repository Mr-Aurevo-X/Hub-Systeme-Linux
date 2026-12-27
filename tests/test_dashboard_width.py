# SPDX-License-Identifier: GPL-3.0-or-later
"""Long disk paths and addresses must not push the dashboard out of the window."""

from __future__ import annotations

import pytest

gi = pytest.importorskip("gi")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Gtk  # noqa: E402

if not Gtk.init_check():
    pytest.skip("no display", allow_module_level=True)

from ui.components import MetricRow, Sparkline  # noqa: E402

_LONG_KEY = "/run/media/user/0123456789ABCDEF0123456789 (/dev/nvme0n1p3)"
_LONG_VALUE = "up · 192.168.1.2, 2a02:a03f:aed2:3a01:a5fb:cded:5dd8:10ab%br-0123456789ab"


def _min_width(widget: Gtk.Widget) -> int:
    return widget.measure(Gtk.Orientation.HORIZONTAL, -1)[0]


def test_long_metric_rows_can_shrink() -> None:
    assert _min_width(MetricRow(_LONG_KEY, _LONG_VALUE)) <= 200


def test_long_metric_rows_can_shrink_after_an_update() -> None:
    row = MetricRow("—", "—")
    row.set_key(_LONG_KEY)
    row.set_value(_LONG_VALUE)
    assert _min_width(row) <= 200


def test_three_sparklines_fit_a_narrow_window() -> None:
    assert _min_width(Sparkline()) * 3 <= 480
