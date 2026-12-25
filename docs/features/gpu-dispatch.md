---
Status: active
Owner: CT
Created: 2026-12-25
Last verified: 2026-12-25
Kind: feature
---

# GPU Dispatch

## Sub-features

- `feat.gpu-device-probe` (`llm`; `library`): Detect available GPU/CPU compute devices without failing when optional backends are absent.

## How to get to it

Import `pdomain_ops.gpu` from Python in the locked `uv` environment.

## Driving it

```sh verify feat.gpu-device-probe
uv run python -c "import pdomain_ops.gpu.device as d; print(d)"
```

## Gotchas

- Optional GPU backends (`torch`, `cupy`) are not required in the base `dev` environment; device probing falls back cleanly.
