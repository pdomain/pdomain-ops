"""Tests for update version-check helpers."""

from __future__ import annotations

import pytest

from pdomain_ops.suite.update import check_latest, compare_versions, parse_index_versions

_NAME = "pdomain-ocr-simple-gui"
_RELEASES = "https://github.com/pdomain/pdomain-ocr-simple-gui/releases/download"


def _link(tag: str, filename: str, fragment: str = "#sha256=" + "a" * 64) -> str:
    """One anchor in the layout the live pdomain index serves."""
    return f'<a href="{_RELEASES}/{tag}/{filename}{fragment}">{filename}</a><br>\n'


def _page(*links: str) -> str:
    return (
        '<!DOCTYPE html>\n<html><head>\n<meta name="pypi:repository-version" content="1.0">\n'
        f"<title>Links for {_NAME}</title>\n</head><body>\n<h1>Links for {_NAME}</h1>\n"
        f"{''.join(links)}</body></html>\n"
    )


def _wheel(version: str, fragment: str = "#sha256=" + "a" * 64) -> str:
    return _link(f"v{version}", f"pdomain_ocr_simple_gui-{version}-py3-none-any.whl", fragment)


def _sdist(version: str) -> str:
    return _link(f"v{version}", f"pdomain_ocr_simple_gui-{version}.tar.gz")


class _Response:
    def __init__(self, text: str) -> None:
        self.text: str = text

    def raise_for_status(self) -> None:
        return None


@pytest.fixture(autouse=True)
def installed_gui(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pretend the GUI is installed; this library's environment lacks it."""
    monkeypatch.setattr("importlib.metadata.version", lambda _name: "0.5.0")


def _latest(page: str) -> object:
    result = check_latest(
        _NAME, "https://index.invalid/simple/", fetch=lambda _url: _Response(page)
    )
    assert result["changelog_url"] is not None, "check failed closed"
    return result["latest"]


@pytest.mark.parametrize("fragment", ["#sha256=" + "0f" * 32, ""])
def test_parse_wheel_links_with_and_without_fragment(fragment: str) -> None:
    page = _page(_wheel("0.5.6", fragment), _wheel("0.5.7", fragment))

    assert parse_index_versions(page, _NAME) == ["0.5.6", "0.5.7"]


@pytest.mark.parametrize("name", [_NAME, "pdomain_ocr_simple_gui", "Pdomain-OCR.Simple_GUI"])
def test_parse_treats_name_separators_as_equal(name: str) -> None:
    assert parse_index_versions(_page(_wheel("0.5.7")), name) == ["0.5.7"]


def test_parse_ignores_sdists_and_other_distributions() -> None:
    page = _page(
        _wheel("0.5.6"),
        _sdist("0.5.7"),
        _link("v9.0.0", "pdomain_ocr_simple_gui_extra-9.0.0-py3-none-any.whl"),
        _link("v9.0.0", "not-a-wheel-name.whl"),
    )

    assert parse_index_versions(page, _NAME) == ["0.5.6"]


def test_parse_skips_a_malformed_link_and_keeps_the_rest() -> None:
    bad = '<a href="http://[bad/x.whl">x.whl</a><br>\n'

    assert parse_index_versions(_page(bad, _wheel("0.5.7")), _NAME) == ["0.5.7"]


def test_latest_is_the_highest_version_not_the_last_link() -> None:
    page = _page(_wheel("0.3.10"), _wheel("0.10.0"), _wheel("0.3.9"))

    assert _latest(page) == "0.10.0"


@pytest.mark.parametrize("unstable", ["0.6.0rc1", "0.6.0.dev2", "1.0.0a1"])
def test_latest_skips_prerelease_and_dev_versions(unstable: str) -> None:
    assert _latest(_page(_wheel("0.5.7"), _wheel(unstable))) == "0.5.7"


def test_compare_versions_update_available() -> None:
    assert compare_versions(current="0.9.0", latest="0.10.0") is True
    assert compare_versions(current="0.10.0", latest="0.10.0") is False
    assert compare_versions(current="0.11.0", latest="0.10.0") is False
