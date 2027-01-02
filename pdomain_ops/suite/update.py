"""Version-check, editable-install guard, and gated upgrade for pdomain-ops."""

from __future__ import annotations

import json
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote, urlsplit

from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version
from typing_extensions import override

if TYPE_CHECKING:
    from collections.abc import Callable


# ---------------------------------------------------------------------------
# Version comparison helpers (no network)
# ---------------------------------------------------------------------------


class _LinkCollector(HTMLParser):
    """Collect the ``href`` of every anchor in a simple-index page."""

    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    @override
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.hrefs.extend(value for key, value in attrs if key == "href" and value)


def parse_index_versions(html: str, dist_name: str) -> list[str]:
    """Extract wheel version strings from a PEP 503 simple-index HTML page.

    Links may carry a ``#sha256=...`` fragment. Source distributions, wheels of
    other distributions and malformed filenames are skipped.

    Parameters
    ----------
    html:
        Raw HTML text of the simple-index page.
    dist_name:
        Distribution name, e.g. ``"pdomain-ocr-simple-gui"``.

    Returns:
    -------
    list[str]
        Version strings in document order (not sorted), including prereleases.
    """
    collector = _LinkCollector()
    collector.feed(html)
    wanted = canonicalize_name(dist_name)
    versions: list[str] = []
    for href in collector.hrefs:
        try:
            filename = unquote(urlsplit(href).path.rsplit("/", 1)[-1])
            if not filename.endswith(".whl"):
                continue
            name, version, _build, _tags = parse_wheel_filename(filename)
        except ValueError:
            continue
        if name == wanted:
            versions.append(str(version))
    return versions


def compare_versions(*, current: str, latest: str) -> bool:
    """Return True when *latest* is strictly newer than *current*.

    Parameters
    ----------
    current:
        The installed version string.
    latest:
        The latest available version string.
    """
    return Version(latest) > Version(current)


# ---------------------------------------------------------------------------
# Network version check (injectable fetch seam)
# ---------------------------------------------------------------------------


def check_latest(
    dist_name: str,
    index_url: str,
    *,
    fetch: Callable[[str], Any] | None = None,
) -> dict[str, object]:
    """Query the PEP 503 index for the latest stable release of *dist_name*.

    The highest version wins, whatever the link order. Prerelease and dev
    versions are ignored.

    Parameters
    ----------
    dist_name:
        Distribution name, e.g. ``"pdomain-ocr-simple-gui"``.
    index_url:
        Base URL of the simple index, e.g.
        ``"https://pdomain.github.io/pdomain-index-pip/simple"``.
    fetch:
        Injectable HTTP GET callable.  Defaults to ``httpx.get``.
        Must accept a URL string and return an object with ``.text`` and
        ``.raise_for_status()``.

    Returns:
    -------
    dict
        Keys: ``current``, ``latest``, ``update_available``, ``changelog_url``,
        ``channel``.  On network/parse failure returns ``update_available=False``.
    """
    import importlib.metadata

    try:
        current = importlib.metadata.version(dist_name)
    except importlib.metadata.PackageNotFoundError:
        current = "unknown"

    # Offline / error-safe sentinel
    _safe: dict[str, object] = {
        "current": current,
        "latest": current,
        "update_available": False,
        "changelog_url": None,
        "channel": "stable",
    }

    if fetch is None:
        try:
            import httpx

            fetch = httpx.get
        except ImportError:  # pragma: no cover
            return _safe

    # Normalise index URL: strip trailing slash, add the dist slug
    base = index_url.rstrip("/")
    norm_name = dist_name.lower().replace("_", "-")
    url = f"{base}/{norm_name}/"

    try:
        resp = fetch(url)
        resp.raise_for_status()
        versions = parse_index_versions(resp.text, dist_name)
        stable = [v for v in versions if not Version(v).is_prerelease]
        if not stable:
            return _safe
        latest = max(stable, key=Version)
        update_available = compare_versions(current=current, latest=latest)
    except Exception:  # noqa: BLE001  # update checks fail closed on registry or version errors
        return _safe
    else:
        return {
            "current": current,
            "latest": latest,
            "update_available": update_available,
            "changelog_url": f"{base}/{norm_name}/",
            "channel": "stable",
        }


# ---------------------------------------------------------------------------
# Editable-install detection
# ---------------------------------------------------------------------------


def is_editable_install(dist_name: str) -> bool:
    """Return True if *dist_name* is installed in editable / local-dev mode.

    Two detection paths:
    1. ``.pd-local-mode`` marker file in the active venv.
    2. ``direct_url.json`` in the dist-info directory flags editable install
       via ``importlib.metadata``.
    """
    import importlib.metadata
    import sys

    # Check the .pd-local-mode marker
    venv = Path(sys.prefix)
    if (venv / ".pd-local-mode").exists():
        return True

    # Check importlib.metadata direct_url.json for editable flag
    try:
        dist = importlib.metadata.distribution(dist_name)
        # direct_url.json is part of the dist-info when installed editable
        # read_text returns None on missing file — never raises FileNotFoundError
        direct_url_text = dist.read_text("direct_url.json")
        if direct_url_text:
            direct_url = json.loads(direct_url_text)
            # PEP 610: editable installs have dir_info.editable = True
            dir_info = direct_url.get("dir_info", {})
            if dir_info.get("editable", False):
                return True
    except Exception:  # noqa: BLE001, S110  # best-effort: assume not editable on any metadata error
        pass

    return False


# ---------------------------------------------------------------------------
# Rollback path helper
# ---------------------------------------------------------------------------


def _rollback_path(dist_name: str) -> Path:
    """Return the path where the previous version is recorded before upgrade."""
    from platformdirs import user_data_dir

    data_dir = Path(user_data_dir("pd-suite"))
    data_dir.mkdir(parents=True, exist_ok=True)
    safe_name = dist_name.replace("-", "_")
    return data_dir / f"{safe_name}_rollback.json"


def installed_version(dist_name: str) -> str:
    """Return the currently installed version of *dist_name*."""
    import importlib.metadata

    try:
        return importlib.metadata.version(dist_name)
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


# ---------------------------------------------------------------------------
# Editable-install guard error
# ---------------------------------------------------------------------------


class EditableInstallError(RuntimeError):
    """Raised when an upgrade is requested on an editable / local-dev install."""


# ---------------------------------------------------------------------------
# Gated upgrade + rollback record
# ---------------------------------------------------------------------------


def apply_upgrade(
    dist_name: str,
    *,
    run: Callable[..., Any] | None = None,
) -> bool:
    """Run ``uv tool upgrade <dist_name>`` with safety guards.

    Returns ``True`` when the installed version of *dist_name* changed after the
    upgrade, and ``False`` when nothing changed.

    Raises:
        EditableInstallError: When *dist_name* is an editable / local-dev install.
    """
    import importlib

    if is_editable_install(dist_name):
        raise EditableInstallError(
            f"Refusing to upgrade editable/local-dev install of {dist_name!r}. "
            "Uninstall the editable install first, then use 'uv tool install'."
        )

    if run is None:
        run = subprocess.run

    # Record the previous version for rollback before upgrading
    prev_version = installed_version(dist_name)
    rollback_file = _rollback_path(dist_name)
    rollback_file.write_text(
        json.dumps({"dist_name": dist_name, "previous_version": prev_version}),
        encoding="utf-8",
    )

    cmd = ["uv", "tool", "upgrade", dist_name]
    run(cmd, check=True)
    importlib.invalidate_caches()
    return installed_version(dist_name) != prev_version
