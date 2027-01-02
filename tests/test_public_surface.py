import subprocess
import sys

import pytest


def test_top_level_exports_present():
    from pdomain_ops import SuiteAdapters, mount_routes
    from pdomain_ops.gpu import LongJobRunner, StageDispatcher, pick_device
    from pdomain_ops.suite import InstalledApp, SuiteApp, UIPrefs

    assert mount_routes is not None
    assert SuiteAdapters is not None
    assert SuiteApp is not None
    assert InstalledApp is not None
    assert UIPrefs is not None
    assert StageDispatcher is not None
    assert LongJobRunner is not None
    assert pick_device is not None


def test_universal_pages_surface_is_top_level_importable() -> None:
    from pdomain_ops import (
        PageChangeEntry,
        PagePayload,
        PageRecord,
        ProjectRecord,
        ProvenanceGraph,
        ProvenanceNode,
        RotationSource,
        build_provenance_summary,
    )

    assert PageRecord.__name__ == "PageRecord"
    assert RotationSource.AUTO == "auto"
    assert callable(build_provenance_summary)
    _ = (PageChangeEntry, PagePayload, ProjectRecord, ProvenanceGraph, ProvenanceNode)


def test_lifecycle_modules_are_not_top_level_exports() -> None:
    import pdomain_ops

    assert "BlobStore" not in pdomain_ops.__all__
    assert "PageAggregate" not in pdomain_ops.__all__


def test_shared_paths_surface_importable() -> None:
    from pdomain_ops.suite.shared_paths import (
        SharedPathsLockTimeout,
        publish_shared_path,
        resolve_shared_path,
    )

    assert callable(publish_shared_path)
    assert callable(resolve_shared_path)
    assert issubclass(SharedPathsLockTimeout, Exception)


def test_package_import_is_lazy_and_skips_heavy_submodules() -> None:
    probe = (
        "import json, sys, pdomain_ops; "
        "heavy = ['fastapi', 'starlette', 'pydantic', 'eventsourcing', "
        "'uvicorn', 'httpx', 'pdomain_ops.suite.routes', 'pdomain_ops.pages']; "
        "loaded = [m for m in heavy if m in sys.modules]; "
        "print(json.dumps(loaded))"
    )
    proc = subprocess.run(
        [sys.executable, "-B", "-c", probe],
        capture_output=True,
        text=True,
        check=True,
    )
    assert proc.stdout.strip() == "[]"


def test_lazy_all_exports_and_unknown_attr() -> None:
    import pdomain_ops

    exported = set(pdomain_ops.__all__)
    assert exported.issubset(set(dir(pdomain_ops)))
    for name in pdomain_ops.__all__:
        assert getattr(pdomain_ops, name) is not None
    missing_name = "does_not_exist_attr"
    with pytest.raises(AttributeError):
        _ = getattr(pdomain_ops, missing_name)
