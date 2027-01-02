---
Status: active
Owner: CT
Created: 2026-05-19
Last verified: 2027-01-01
Kind: process
---

# pdomain-ops

Shared Python operations library for the `pdomain-*` suite, imported by every `pdomain-*` SPA
backend: suite plumbing (registry, prefs, sibling-spawn, desktop), GPU dispatch
(`StageDispatcher` / `LongJobRunner`), and `schemas.emit`. `CLAUDE.md` is a symlink to this file.

## Where truth lives

- **Current state, roadmap & decisions:** `docs/context/current-state.md`, `docs/context/intent-map.md`, `docs/context/decisions.md`.
- **Architecture & features:** `docs/architecture/batched-ocr-dispatch.md`, `docs/architecture/book-contracts-boundary.md`, `docs/architecture/suite-services.md`, `docs/features/README.md`, [`docs/README.md`](docs/README.md).
- **Issues:** local tracker in [`docs/issues/README.md`](docs/issues/README.md).
- **Conventions & docs rules:** [CONVENTIONS.md](CONVENTIONS.md), [AGENT-PRACTICE-DOCS.md](AGENT-PRACTICE-DOCS.md), [CODEX.md](CODEX.md).
- **Live host/repo facts:** run `knowledge-remember index --project pdomain-ops` (or `knowledge_index` MCP); do not hardcode versions, host paths, or milestone counts here.

## Repo-specific invariants

- Keep GPU dispatch (`StageDispatcher` / `LongJobRunner`), suite plumbing, and schema emission compatible with all consuming `pdomain-*` SPA backends.
- Respect the `pdomain-book-contracts` vs `pdomain-book-tools` boundary (`docs/architecture/book-contracts-boundary.md`).
- Use `just local-dev` for side-by-side editing with `../pdomain-book-tools`, and `just update-pdomain-deps` to refresh registry pins.

## Verification gate

- Full gate: `just ci` (`just check` runs the same gate; run `just --list` for other recipes).
- Focused runs: `just test` (forwards pytest selectors through build scratch) or `uv run` tools directly.
