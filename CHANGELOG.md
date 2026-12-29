---
Status: active
Owner: CT
Created: 2026-05-19
Last verified: 2026-12-29
Kind: changelog
---

# Changelog

This changelog is selective; Git tags and history cover releases without a
section below.

## [Unreleased]

## [0.12.9] - 2026-12-29

### Fixed

- The update check reads index links that carry a `#sha256=` fragment, so it
  no longer reports that the latest release cannot be confirmed. It now ignores
  prerelease and dev versions.
- `/api/suite/update` mounted by `mount_routes()` checks the current package
  index instead of a retired address that returns 404.

## [0.12.6] - 2026-11-14

### Changed

- Require `pdomain-book-tools>=0.31.3`, which depends on `opencv-python`
  instead of `opencv-contrib-python`. Environments now hold a single OpenCV
  package, so `import cv2` no longer breaks at random. A packaging test
  asserts this.

## [0.11.1] - 2026-07-14

### Fixed

- GPU dispatch and suite routes now enforce one canonical device vocabulary.
  `pdomain_ops.gpu.device` gains `canonical_execution_device()`, which maps
  `"cuda"` / `"cuda:N"` -> `"local"`, passes through other values, and maps
  `None` -> `None`. It also gains `display_device_id()`, which maps `"local"`
  back to the first `"cuda:N"` in an available-devices list for UI display.
  Before registry lookup, `LocalStageDispatcher.run_stage` now canonicalizes
  each device candidate in this order: explicit `device=`, `device_resolver()`
  output, then `pick_device()`. This change closes a silent-cpu-fallback bug: a
  stored `"cuda:0"` preference from `device_resolver` never matched the
  `cpu`/`local`/`mps`-keyed stage registry. `device_routes.get_device` now wraps
  the resolved device with `display_device_id()`. As a result, `GET
  /api/suite/device` reports a real `cuda:N` id instead of the internal
  `"local"` sentinel.
- `LocalStageDispatcher.run_ocr_batch` now honors `device_resolver` when the
  request carries no explicit device: it canonicalizes `req.device`, then the
  `device_resolver()` output, then falls back to `pick_device()` -- the same
  precedence `run_stage` uses. Previously a batch request with no `device`
  ignored `device_resolver` entirely and always auto-detected.

## [0.10.0] - 2026-06-10

### Fixed

- `LocalFilePrefs` no longer blocks indefinitely on a contended prefs file
  lock. It now acquires `filelock.FileLock` with a finite timeout (default 5s)
  instead of `timeout=-1` (block forever). An orphaned lock holder, such as a
  killed `pytest -n auto` worker or a leftover e2e uvicorn subprocess, used to
  wedge the caller forever. It now raises the new typed `PrefsLockTimeout`, a
  subclass of `filelock.Timeout`. Configure the timeout with the
  `lock_timeout=` constructor arg or the `PDOMAIN_PREFS_LOCK_TIMEOUT` env var.
  `PrefsLockTimeout`, `LocalFilePrefs`, `PrefsAdapter`, and
  `DEFAULT_LOCK_TIMEOUT` are now re-exported from `pdomain_ops.suite`. This
  change is backward compatible: the `PrefsAdapter` Protocol is unchanged, and
  existing callers catching `filelock.Timeout` still work.

## [0.8.4] - 2026-06-05

### Changed

- The `[desktop]` extra now bundles the QT backend on Linux (`qtpy>=2`,
  `PyQt6>=6.7`, `PyQt6-WebEngine>=6.7`). pywebview requires a GUI backend. QT
  supplies a pip-installable backend for isolated `uv tool` venvs.

## [0.7.2] - 2026-06-01

### Changed

- Bump `pdomain-book-tools` floor to `>=0.18.0`. The batch OCR method
  `Document.from_images_ocr_via_doctr` now defaults to `auto_rotate=True`, so
  rotated pages are corrected automatically without any change in ops call-sites.
  Adds a regression test asserting `run_doctr_batch` never suppresses auto-rotation
  (i.e. never passes `auto_rotate=False`).

## [0.7.1] - 2026-06-01

### Added

- `PageAggregate.set_extension(namespace, value)` -- event-backed extension
  mutation. Dumps `value` (a `pydantic.BaseModel`) to a JSON-able dict and
  records an `ExtensionSet` event, so the mutation is captured in the event
  store and survives replay and snapshotting.
- `PageAggregate._record_extension(namespace, data)` -- the `@event("ExtensionSet")`
  command method that applies the deep-copied dict to `record.extensions[namespace]`.

### Fixed

- Extension updates on an already-persisted `PageAggregate` were silently lost
  on reload: mutating `record.extensions` directly does not produce an event,
  so replay rebuilds the aggregate without the mutation. Post-persist extension
  changes must now go through `PageAggregate.set_extension`, which records the
  `ExtensionSet` event. Pre-persist construction via the free
  `set_extension(record, ns, value)` helper in `pdomain_ops.pages.extensions`
  is unaffected.

### Notes

- `ProjectRecord` has no `extensions` field; `ProjectAggregate` does not gain
  a `set_extension` command.
- The free `get_extension` / `set_extension` helpers in
  `pdomain_ops.pages.extensions` are unchanged; they remain the correct tools
  for pre-persist record construction.

## [0.7.0] - 2026-06-01

### Added

- `PageRecord.extensions` — namespaced `dict[str, dict[str, Any]]` field for
  app-specific JSON-able state (e.g. `extensions["labeler"]`, `extensions["prep"]`).
  Serializes through the existing `_PageRecordTranscoding` with no new transcoding
  required (design: page-server v2 §1).
- `pdomain_ops.pages.extensions` — `get_extension` / `set_extension` typed helpers
  for validated access to `PageRecord.extensions` namespaces; re-exported from
  `pdomain_ops.pages` and top-level `pdomain_ops`.
- `pdomain_ops.page_server` — shard/distribute-ready server model:
  `BlobBackend`, `PageStore`, `ShardRouter` `runtime_checkable` Protocols;
  `LocalPageStore` (single-process, `PagesApplication`-backed);
  `SingleShard` (trivial all-local `ShardRouter`);
  `ShardedPageStore` (project-routed composition over a shard map);
  `RemotePageStore` (stub — raises `NotImplementedError` until transport ships).
  Not re-exported at top level — lifecycle consumers only.
- `ProjectAggregate.remove_page(page_id)` — `@event("PageRemoved")` that removes a
  page from the project's ordered list; no-op if absent.

## [0.6.0] - 2026-06-01

### Added

- `pdomain_ops.pages` — universal page value models imported by every pd-*
  page consumer: `PageRecord`, `ProjectRecord`,
  `ProvenanceGraph`/`ProvenanceNode`/`DeadBranch`, `RotationSource`,
  `PageChangeEntry`, `PagePayload`, and `build_provenance_summary`. These are
  re-exported from the top-level `pdomain_ops` package.
- `pdomain_ops.blob_store.BlobStore` — content-addressed SHA256 blob store
  implementing `pdomain_book_tools.ocr.BlobStoreProtocol` (lifecycle consumers).
- `pdomain_ops.page_aggregate` — `PageAggregate`, `ProjectAggregate`, and
  `PagesApplication` (event sourcing; sqlite persistence + snapshotting). Not
  re-exported at top level, so `import pdomain_ops` stays free of the
  `eventsourcing` dependency.

### Changed

- Bumped the `pdomain-book-tools` floor to `>=0.17.0` (the Page
  operational-field split). Adopted its new
  `Document.from_image_ocr_via_doctr -> tuple[Document, int]` return shape.
- Added the `eventsourcing>=9.4,<10` dependency.

## [0.3.1] - 2026-05-30

### Added

- VRAM-aware batched OCR dispatch for the local `StageDispatcher`, including
  DocTR batch-size selection, a shared `run_doctr_batch` worker, sized predictor
  caching, and OOM backoff with CPU fallback.
- Batch request/response DTOs and a `StageDispatcher.run_ocr_batch` Protocol
  seam so future remote dispatchers can implement the same interface.

### Fixed

- Release metadata now points at `pdomain/pdomain-ops` after the repo rename.
- The release workflow now dispatches the `pdomain-ops` package name to
  `pdomain-index-pip`.
- The `pdomain-book-tools` dependency floor now requires `0.15.1`, the first
  release with batched DocTR APIs used by this package.

## [0.3.0] - 2026-05-27

### Breaking

- Distribution renamed from `pdomain-ocr-ops` to `pdomain-ops`. The library
  has outgrown its OCR-specific name. It houses suite plumbing, GPU dispatch,
  prefs, sibling-spawn, port helpers, and SPA bootstrap that are not OCR-specific.
- Python import path changed: `pdomain_ocr_ops` → `pdomain_ops`. All
  downstream consumers must update their dependency pin and imports.
- Console-script entry point renamed: `pdomain-ocr-ops-schemas` →
  `pdomain-ops-schemas`.

## [0.2.3] - 2026-05-24

### Added

- `find_available_port` helper and `register_self(actual_port=)` override for
  SPA bootstrap without EADDRINUSE crashes.

## [0.2.2] - 2026-05-22

### Fixed

- Add `# pyright: ignore[reportMissingTypeStubs]` inline on
  `pdomain_book_tools` import lines in `default_stages.py`. The basedpyright
  baseline stored column-position-based suppressions that matched Python 3.13
  but not Python 3.12. This mismatch left 2 unmatched warnings in CI. Inline
  ignores are stable across Python versions. Removed 2 now-redundant baseline
  entries (275 → 273). pdomain-book-tools is a wheel without `py.typed`
  (genuinely stubless), so this suppression is correct per workspace
  conventions.

## [0.2.1] - 2026-05-19

### Fixed

- Replace workspace-local `path = "../pdomain-book-tools"` source override with a git-rev
  reference. uv applies `[tool.uv.sources]` transitively when resolving dependencies
  of a git-pinned package; the relative path anchor constructed an invalid URL
  (`git+https://…pdomain-ops.git@v0.2.0#subdirectory=../pdomain-book-tools`) and failed.

## [0.2.0] - 2026-05-19

### Added

- GPU dispatch wire-shape types migrated from pdomain-prep-for-pgdp:
  `ProcessPageRequest`, `ProcessPageResponse`, `OcrPageRequest`, `OcrPageResponse`,
  `BatchJobItem`, `BatchJobResult`, `BatchProgressCb`, `GPUBackend` Protocol
  (`pdomain_ops.gpu.types`)
- `ModalStageDispatcher` (renamed from `ModalBackend`; legacy alias kept)
- `SharedContainerStageDispatcher` stub (renamed from `SharedContainerBackend`; legacy alias kept)
- `modal_app.py` — Modal deploy scaffold for `pdomain-ops` app name
- Optional dep group `modal = ["modal>=0.66"]`

## [0.1.0] - 2026-05-10

### Added (v0.1.0)

- Initial release: `StageDispatcher` / `LongJobRunner` Protocols
- `LocalStageDispatcher` + `LocalLongJobRunner` implementations
- `register_default_stages()` for DocTR and Tesseract OCR
- Suite plumbing: `mount_routes()`, `register_self()`, `prefs`, `sibling_spawn`, `desktop`
- `schemas.emit` for JSON Schema generation

## Verification evidence

On 2026-11-07, `git tag --contains <commit> --sort=version:refname` identified
the first release containing each entry formerly listed as unreleased:
`4f94df5` and `af0cead` in `v0.11.1`, `e5f1063` in `v0.10.0`, `53714d6` in
`v0.8.4`, and `5eb341b` in `v0.7.2`. Release dates above come from the tagged
commits. The current device helpers, dispatcher precedence, prefs timeout,
desktop dependency declarations, and auto-rotation regression test still
support those entries. Current dependency floors are in `pyproject.toml`;
historical version sections describe their release, not today's minimums.
