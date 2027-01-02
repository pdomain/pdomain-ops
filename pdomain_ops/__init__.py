"""pdomain-ops: Suite plumbing and GPU dispatch adapters for the pdomain-* suite."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pdomain_ops.pages import (
        DeadBranch,
        PageChangeEntry,
        PagePayload,
        PageRecord,
        ProjectRecord,
        ProvenanceGraph,
        ProvenanceNode,
        RotationSource,
        build_provenance_summary,
        get_extension,
        set_extension,
    )
    from pdomain_ops.suite.routes import mount_routes
    from pdomain_ops.suite.types import SuiteAdapters

    __version__: str

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "DeadBranch": ("pdomain_ops.pages", "DeadBranch"),
    "PageChangeEntry": ("pdomain_ops.pages", "PageChangeEntry"),
    "PagePayload": ("pdomain_ops.pages", "PagePayload"),
    "PageRecord": ("pdomain_ops.pages", "PageRecord"),
    "ProjectRecord": ("pdomain_ops.pages", "ProjectRecord"),
    "ProvenanceGraph": ("pdomain_ops.pages", "ProvenanceGraph"),
    "ProvenanceNode": ("pdomain_ops.pages", "ProvenanceNode"),
    "RotationSource": ("pdomain_ops.pages", "RotationSource"),
    "SuiteAdapters": ("pdomain_ops.suite.types", "SuiteAdapters"),
    "build_provenance_summary": ("pdomain_ops.pages", "build_provenance_summary"),
    "get_extension": ("pdomain_ops.pages", "get_extension"),
    "mount_routes": ("pdomain_ops.suite.routes", "mount_routes"),
    "set_extension": ("pdomain_ops.pages", "set_extension"),
}

__all__ = [
    "DeadBranch",
    "PageChangeEntry",
    "PagePayload",
    "PageRecord",
    "ProjectRecord",
    "ProvenanceGraph",
    "ProvenanceNode",
    "RotationSource",
    "SuiteAdapters",
    "__version__",
    "build_provenance_summary",
    "get_extension",
    "mount_routes",
    "set_extension",
]


if not TYPE_CHECKING:

    def __getattr__(name: str) -> Any:
        if name == "__version__":
            from importlib.metadata import version

            resolved: Any = version("pdomain-ops")
            globals()[name] = resolved
            return resolved
        target = _LAZY_EXPORTS.get(name)
        if target is None:
            raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
        import importlib

        module_name, attr_name = target
        value: Any = getattr(importlib.import_module(module_name), attr_name)
        globals()[name] = value
        return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
