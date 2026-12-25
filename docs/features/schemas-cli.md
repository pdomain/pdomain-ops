---
Status: active
Owner: CT
Created: 2026-12-25
Last verified: 2026-12-25
Kind: feature
---

# Schemas CLI

## Sub-features

- `feat.schemas-emit` (`human`, `llm`; `cli`): Emit JSON schemas for shared `pdomain-ops` models via `pdomain-ops-schemas`.

## How to get to it

Run `uv run pdomain-ops-schemas` from the repository root.

## Driving it

```sh verify feat.schemas-emit
uv run pdomain-ops-schemas --help >/dev/null
```

## Gotchas

- Requires the locked `uv` environment (`uv sync --locked --group dev`).
