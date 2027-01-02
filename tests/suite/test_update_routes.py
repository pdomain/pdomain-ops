"""Tests for /api/suite/update GET/POST routes."""

from __future__ import annotations

import subprocess

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pdomain_ops.suite.routes import mount_routes
from pdomain_ops.suite.update import EditableInstallError
from pdomain_ops.suite.update_routes import mount_update_routes


def test_get_update(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "pdomain_ops.suite.update_routes.check_latest",
        lambda **k: {
            "current": "0.9.0",
            "latest": "0.10.0",
            "update_available": True,
            "changelog_url": "x",
            "channel": "stable",
        },
    )
    app = FastAPI()
    mount_update_routes(app, dist_name="pdomain-ocr-simple-gui", index_url="https://x")
    r = TestClient(app).get("/api/suite/update")
    assert r.status_code == 200
    assert r.json()["update_available"] is True


def test_post_update_invokes_apply(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, str] = {}
    monkeypatch.setattr(
        "pdomain_ops.suite.update_routes.apply_upgrade",
        lambda dist, **k: seen.setdefault("dist", dist),
    )
    app = FastAPI()
    mount_update_routes(app, dist_name="pdomain-ocr-simple-gui", index_url="https://x")
    r = TestClient(app).post("/api/suite/update")
    assert r.status_code in (200, 202)
    assert seen["dist"] == "pdomain-ocr-simple-gui"


def test_post_update_returns_409_on_editable(monkeypatch: pytest.MonkeyPatch) -> None:
    """EditableInstallError raised by apply_upgrade maps to HTTP 409."""

    def raise_editable(dist: str, **k: object) -> None:
        raise EditableInstallError(f"{dist!r} is editable")

    monkeypatch.setattr(
        "pdomain_ops.suite.update_routes.apply_upgrade",
        raise_editable,
    )
    app = FastAPI()
    mount_update_routes(app, dist_name="pdomain-ocr-simple-gui", index_url="https://x")
    r = TestClient(app).post("/api/suite/update")
    assert r.status_code == 409
    assert "editable" in r.json()["detail"]


def test_post_update_returns_502_on_upgrade_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    """CalledProcessError from the subprocess maps to HTTP 502."""

    def raise_cpe(dist: str, **k: object) -> None:
        raise subprocess.CalledProcessError(1, ["uv", "tool", "upgrade", dist])

    monkeypatch.setattr(
        "pdomain_ops.suite.update_routes.apply_upgrade",
        raise_cpe,
    )
    app = FastAPI()
    mount_update_routes(app, dist_name="pdomain-ocr-simple-gui", index_url="https://x")
    r = TestClient(app).post("/api/suite/update")
    assert r.status_code == 502
    assert "upgrade failed" in r.json()["detail"]


def _index_used_by_mount_routes(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    seen: list[str] = []

    def fake_check(*, dist_name: str, index_url: str) -> dict[str, object]:
        seen.append(index_url)
        return {"current": dist_name, "latest": dist_name, "update_available": False}

    monkeypatch.setattr("pdomain_ops.suite.update_routes.check_latest", fake_check)
    app = FastAPI()
    mount_routes(app)
    assert TestClient(app).get("/api/suite/update").status_code == 200
    return seen


def test_mount_routes_checks_the_canonical_index(monkeypatch: pytest.MonkeyPatch) -> None:
    """The suite mount must not override the index with a retired address."""
    monkeypatch.delenv("PDOMAIN_INDEX_URL", raising=False)

    seen = _index_used_by_mount_routes(monkeypatch)

    assert seen == ["https://pdomain.github.io/pdomain-index-pip/simple/"]


def test_mount_routes_reads_the_index_variable_when_mounting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PDOMAIN_INDEX_URL", "https://mirror.invalid/simple/")

    assert _index_used_by_mount_routes(monkeypatch) == ["https://mirror.invalid/simple/"]


@pytest.mark.parametrize(
    ("versions", "expected_restart"),
    [(["0.9.0", "0.9.0"], False), (["0.9.0", "0.10.0"], True)],
)
def test_post_update_restart_required_reflects_version_change(
    monkeypatch: pytest.MonkeyPatch, tmp_path, versions: list[str], expected_restart: bool
) -> None:
    it = iter(versions)
    monkeypatch.setattr("pdomain_ops.suite.update.is_editable_install", lambda dist: False)
    monkeypatch.setattr("pdomain_ops.suite.update.installed_version", lambda dist: next(it))
    monkeypatch.setattr(
        "pdomain_ops.suite.update._rollback_path", lambda dist: tmp_path / "rb.json"
    )
    monkeypatch.setattr("pdomain_ops.suite.update.subprocess.run", lambda cmd, **k: None)
    app = FastAPI()
    mount_update_routes(app, dist_name="pdomain-ocr-simple-gui", index_url="https://x")
    r = TestClient(app).post("/api/suite/update")
    assert r.status_code == 200
    assert r.json() == {"restart_required": expected_restart}
