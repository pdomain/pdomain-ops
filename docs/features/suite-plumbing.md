---
Status: active
Owner: CT
Created: 2026-12-25
Last verified: 2026-12-25
Kind: feature
---

# Suite Plumbing

## Sub-features

- `feat.suite-registry` (`llm`; `library`): Read and write `pdomain-*` suite registry entries and preferences in isolated storage.

## How to get to it

Import `pdomain_ops.suite` from Python in the locked `uv` environment.

## Driving it

```sh verify feat.suite-registry
uv run python -c "import pdomain_ops.suite.registry as r; assert hasattr(r, 'LocalTomlSuiteRegistry') and hasattr(r, 'InstalledApp')"
```

## Gotchas

- Always point registry and prefs paths at a scratch directory so real user state is untouched.
