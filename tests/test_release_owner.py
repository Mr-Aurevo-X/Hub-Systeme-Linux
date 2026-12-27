# SPDX-License-Identifier: GPL-3.0-or-later
"""Updates work before and after the repository moves from Mr-Aurevo-X to MrAurevo (no network)."""
from __future__ import annotations

import email
import io
import json
import urllib.error
import urllib.request
import urllib.response

import pytest

from core import updater

REPO = "Hub-Systeme-Linux"
ASSET = f"v99.0.0/{updater.FLATPAK_ASSET}"
ASKED = f"https://api.github.com/repos/Mr-Aurevo-X/{REPO}/releases/latest"
MOVED = "https://api.github.com/repositories/123456/releases/latest"


def _asset(owner: str) -> str:
    return f"https://github.com/{owner}/{REPO}/releases/download/{ASSET}"


class MovedRepository(urllib.request.HTTPSHandler):
    """api.github.com after a transfer: 301 to /repositories/<id>, then the release."""

    def __init__(self, location: str = MOVED) -> None:
        super().__init__()
        self.location = location
        self.asked: list[str] = []

    def https_open(self, req: urllib.request.Request) -> urllib.response.addinfourl:
        self.asked.append(req.full_url)
        if req.full_url == self.location:
            code, headers = 200, ""
            body: dict = {
                "tag_name": "v99.0.0",
                "html_url": f"https://github.com/MrAurevo/{REPO}/releases/tag/v99.0.0",
                "assets": [{"name": updater.FLATPAK_ASSET, "browser_download_url": _asset("MrAurevo")}],
            }
        else:
            code, headers, body = 301, f"Location: {self.location}\n\n", {"message": "Moved Permanently"}
        answer = urllib.response.addinfourl(
            io.BytesIO(json.dumps(body).encode()), email.message_from_string(headers), req.full_url, code
        )
        answer.msg = "stub"
        return answer


def _use(monkeypatch: pytest.MonkeyPatch, github: MovedRepository) -> None:
    monkeypatch.setattr(
        updater,
        "_opener",
        lambda: urllib.request.build_opener(updater._BlockHttpHandler(), updater._SafeRedirectHandler(), github),
    )


@pytest.mark.parametrize("owner", ["Mr-Aurevo-X", "MrAurevo", "mraurevo", "mr-aurevo-x"])
def test_both_owners_are_accepted(owner: str) -> None:
    assert updater._require_allowed_url(_asset(owner), kind="download") == _asset(owner)
    page = f"https://github.com/{owner}/{REPO}/releases/tag/v99.0.0"
    assert updater._require_allowed_url(page) == page


@pytest.mark.parametrize(
    "url",
    [
        _asset("mr-aurevo"),
        _asset("mraurevox"),
        _asset("evil/MrAurevo"),
        _asset("MrAurevo").replace("github.com", "github.com.evil.example"),
        _asset("MrAurevo").replace("github.com", "github.com@evil.example"),
        _asset("MrAurevo").replace("https://", "http://"),
        _asset("MrAurevo").replace(REPO, f"{REPO}-evil"),
        _asset("MrAurevo").replace(REPO, "linux-releases"),
        f"https://github.com/MrAurevo/{REPO}",
        f"https://github.com/MrAurevo/{REPO}/../../evil/repo/releases/download/x.flatpak",
        f"https://github.com/MrAurevo/{REPO}/%2e%2e/%2E./evil/repo/releases/download/x.flatpak",
        MOVED,
    ],
)
def test_everything_else_is_refused(url: str) -> None:
    for kind in ("download", "any", "api"):
        with pytest.raises(updater.UpdateError):
            updater._require_allowed_url(url, kind=kind)


def test_queried_address_is_unchanged() -> None:
    assert updater.FLATPAK_RELEASES_LATEST_API == ASKED


def test_redirect_after_the_move_is_followed(monkeypatch: pytest.MonkeyPatch) -> None:
    github = MovedRepository()
    _use(monkeypatch, github)
    found = updater.check_for_update(raise_on_error=True)
    assert github.asked == [ASKED, MOVED]
    assert found is not None
    assert found["version"] == "99.0.0"
    assert found["download_url"] == _asset("MrAurevo")
    assert _asset("MrAurevo") in updater.format_update_dialog_commands(found)


@pytest.mark.parametrize(
    "location",
    [
        "https://api.github.com/repositories/123456/contents/x",
        "https://api.github.com/repositories/12x/releases/latest",
        "https://api.github.com/repositories/1/releases/../../../user",
        "https://api.github.com.evil.example/repositories/1/releases/latest",
        "https://api.github.com@evil.example/repositories/1/releases/latest",
        "http://api.github.com/repositories/1/releases/latest",
        "https://api.github.com/repos/evil/malware/releases/latest",
    ],
)
def test_other_redirects_are_refused(monkeypatch: pytest.MonkeyPatch, location: str) -> None:
    github = MovedRepository(location)
    _use(monkeypatch, github)
    with pytest.raises(updater.UpdateError):
        updater._http_json(ASKED)
    assert github.asked == [ASKED]


def test_moved_address_is_only_followed_from_the_releases_api(monkeypatch: pytest.MonkeyPatch) -> None:
    github = MovedRepository()
    _use(monkeypatch, github)
    with pytest.raises(updater.UpdateError):
        updater._http_json(MOVED)
    with pytest.raises(updater.UpdateError):
        updater._opener().open(_asset("MrAurevo"))
    assert github.asked == [_asset("MrAurevo")]
