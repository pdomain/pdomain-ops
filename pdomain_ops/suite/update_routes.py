"""FastAPI routes for the in-app update control.

Mounts GET/POST /api/suite/update onto a FastAPI application.
"""

from __future__ import annotations

import os
import subprocess
from typing import TYPE_CHECKING

from pydantic import BaseModel

from pdomain_ops.suite.update import EditableInstallError, apply_upgrade, check_latest

if TYPE_CHECKING:
    from fastapi import FastAPI

#: Fallback index URL; matches [[tool.uv.index]] url in pyproject.toml exactly.
_DEFAULT_INDEX_URL = "https://pdomain.github.io/pdomain-index-pip/simple/"


class UpdateInfo(BaseModel):
    """Shape returned by GET /api/suite/update."""

    current: str
    latest: str
    update_available: bool
    changelog_url: str | None = None
    channel: str = "stable"


def mount_update_routes(
    app: FastAPI,
    *,
    dist_name: str,
    index_url: str | None = None,
) -> None:
    """Mount update-check and apply routes onto *app*.

    Parameters
    ----------
    app:
        The FastAPI application to mount routes onto.
    dist_name:
        Distribution name of the application, e.g. ``"pdomain-ocr-simple-gui"``.
    index_url:
        Base URL of the simple index to query for latest releases.
        Defaults to the ``PDOMAIN_INDEX_URL`` env var, read when mounting, or the
        canonical pdomain-index-pip.
    """
    resolved_url = (
        index_url
        if index_url is not None
        else os.environ.get("PDOMAIN_INDEX_URL", _DEFAULT_INDEX_URL)
    )

    @app.get("/api/suite/update", response_model=UpdateInfo)
    def get_update() -> UpdateInfo:
        result = check_latest(dist_name=dist_name, index_url=resolved_url)
        return UpdateInfo(
            current=str(result["current"]),
            latest=str(result["latest"]),
            update_available=bool(result["update_available"]),
            changelog_url=str(result["changelog_url"]) if result.get("changelog_url") else None,
            channel=str(result.get("channel", "stable")),
        )

    @app.post("/api/suite/update")
    def post_update() -> dict[str, object]:
        from fastapi import HTTPException

        try:
            changed = apply_upgrade(dist_name)
        except EditableInstallError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except subprocess.CalledProcessError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"upgrade failed: {exc}",
            ) from exc
        return {"restart_required": bool(changed)}
