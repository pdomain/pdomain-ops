---
name: verify-app
description: Layer 3 runtime verification for pdomain-ops CLI and library surfaces.
---

# Verify pdomain-ops

Runtime verification for `pdomain-ops` (the shared Python operations library and `pdomain-ops-schemas` CLI for the `pdomain-*` suite). Complements `just check` and `agent-verify` static hooks.

## Launch

`pdomain-ops` is a Python library with a single CLI entrypoint (`pdomain-ops-schemas`) and no long-running daemon. Sync the locked environment before driving any surface:

```sh
uv sync --locked --group dev
```

Use a disposable scratch directory (`SCRATCH_DIR=$(mktemp -d)`) and pass `TMPDIR="$SCRATCH_DIR"` so verification never touches user config or state directories.

## Doctor

Confirm required tools and the package entrypoint are available:

```sh
command -v uv just agent-practice-docs agent-practice-sprawl
uv run pdomain-ops-schemas --help >/dev/null
```

## Drive

Run the deterministic verification blocks in `docs/features/*.md` against an isolated scratch directory:

- `feat.schemas-emit`: invoke `uv run pdomain-ops-schemas` to emit JSON schemas into `$SCRATCH_DIR` and verify valid JSON output.
- `feat.suite-registry`: exercise `pdomain_ops.suite.registry` read/write round-trip against an isolated scratch path.
- `feat.gpu-device-probe`: exercise `pdomain_ops.gpu.device` detection and confirm structured device info is returned without crashing when optional GPU backends are absent.

## Evidence

Record command transcripts and exit statuses under `$SCRATCH_DIR/evidence/` (or the caller's `EVIDENCE_DIR`).

- **Pass**: exit code 0 and expected output/files verified.
- **Fail**: non-zero exit code or missing/malformed output.
- **`Unrun (<reason>)`**: prerequisite unavailable (for example, no physical GPU for hardware-only checks).

## Live install

Inapplicable: `pdomain-ops` is a Python library consumed as a package dependency by `pdomain-*` applications and has no live host install surface.

## Cleanup

Remove the temporary scratch directory after copying any needed evidence summary:

```sh
rm -rf "$SCRATCH_DIR"
```

## Helpers

No extra wrapper scripts are required beyond `uv run` and `just test`.

## Feature-to-Source Map

| Feature doc | Source paths |
|---|---|
| `docs/features/schemas-cli.md` | `pdomain_ops/schemas/**` |
| `docs/features/suite-plumbing.md` | `pdomain_ops/suite/**` |
| `docs/features/gpu-dispatch.md` | `pdomain_ops/gpu/**` |
