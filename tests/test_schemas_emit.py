import json
import subprocess
import sys
from pathlib import Path

import pytest

from pdomain_ops.schemas.emit import emit_schemas

# Locate the repo root from this test file so the schemas-emit subprocess
# runs from the correct cwd in any checkout. Previously hardcoded to
# /workspaces/ocr-container/pdomain-ocr-ops, which only existed in the local
# dev container and failed everywhere else (including CI).
_REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def emitted_schemas() -> dict:
    """Invoke `python -m pdomain_ops.schemas` once per module and parse its JSON."""
    result = subprocess.run(
        [sys.executable, "-m", "pdomain_ops.schemas"],
        capture_output=True,
        text=True,
        cwd=str(_REPO_ROOT),
    )
    assert result.returncode == 0, f"schemas emit failed:\n{result.stderr}"
    return json.loads(result.stdout)


def test_emit_returns_top_level_dict(emitted_schemas: dict):
    assert isinstance(emitted_schemas, dict)
    assert len(emitted_schemas) > 0
    assert emitted_schemas == emit_schemas()


def test_emit_includes_suite_app(emitted_schemas: dict):
    assert "SuiteApp" in emitted_schemas
    schema = emitted_schemas["SuiteApp"]
    props = schema.get("properties", {})
    assert "app_id" in props
    assert "display_name" in props
    assert "package" in props
    assert "default_port" in props
    assert "icon" in props


def test_emit_includes_installed_app(emitted_schemas: dict):
    assert "InstalledApp" in emitted_schemas


def test_emit_includes_ui_prefs_and_common_ui_prefs(emitted_schemas: dict):
    assert "UIPrefs" in emitted_schemas
    assert "CommonUIPrefs" in emitted_schemas


def test_emit_includes_layer_colors(emitted_schemas: dict):
    assert "LayerColors" in emitted_schemas


def test_emit_includes_stage_result(emitted_schemas: dict):
    assert "StageResult" in emitted_schemas


def test_emit_includes_job_status_job_event_job_spec(emitted_schemas: dict):
    assert "JobStatus" in emitted_schemas
    assert "JobEvent" in emitted_schemas
    assert "JobSpec" in emitted_schemas


def test_emit_includes_launch_result_discriminated_union(emitted_schemas: dict):
    assert "LaunchResult" in emitted_schemas
    schema = emitted_schemas["LaunchResult"]
    # Should use oneOf or anyOf with discriminator
    assert "oneOf" in schema or "anyOf" in schema


def test_emit_stage_result_device_field_is_string(emitted_schemas: dict):
    schema = emitted_schemas["StageResult"]
    # device is now a plain str (supports "local" | "mps" | "cpu" | "cuda:N" | "modal" | "shared_container")
    props = schema.get("properties", {})
    device_schema = props.get("device", {})
    assert device_schema.get("type") == "string", (
        f"Expected device to be a string type, got: {device_schema}"
    )


def test_emit_includes_doctr_export_models(emitted_schemas: dict):
    assert "DoctrExportManifest" in emitted_schemas
    assert "DoctrExportProject" in emitted_schemas
    assert "DoctrExportTaskStats" in emitted_schemas
    schema = emitted_schemas["DoctrExportManifest"]
    props = schema.get("properties", {})
    assert "schema" in props  # alias, not schema_id
    assert "version" in props
    assert "projects" in props
