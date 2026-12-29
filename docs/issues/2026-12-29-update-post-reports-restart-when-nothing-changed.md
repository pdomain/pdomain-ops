---
Status: active
Owner: CT
Created: 2026-12-29
Last verified: 2026-12-29
Kind: issue
Level: I2
---

# The update route asks for a restart when the upgrade changed nothing

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I2
- **Last verified:** 2026-12-29
- **Resolution:** Open
- **Issue type:** Bug
- **Priority:** P2
- **Area:** suite update routes
- **Triage:** Accepted
- **Affected version:** pdomain-ops 0.12.8 and 0.12.9
- **Parent:** None
- **Children:** None
- **Blocked by:** None
- **Blocks:** None
- **Read when:** changing `POST /api/suite/update` or `apply_upgrade`.
- **Search terms:** restart_required, uv tool upgrade, nothing to upgrade, update route.
- **Relates to:** [Shared suite services](../architecture/suite-services.md)

## Summary

`POST /api/suite/update` returns `restart_required: true` whenever
`uv tool upgrade` exits successfully, including when it installed nothing. The
user is told to restart into the same version. Found in review of the update
check fix.

## Outcome / acceptance criteria

- The route returns `restart_required: true` only when the installed version
  changed.

## Evidence / motivation

Observed in source: `post_update` in `pdomain_ops/suite/update_routes.py`
returns a constant after `apply_upgrade`, which returns nothing and does not
compare versions. Not reproduced against a live install.

## Dependencies

- None.

## Next steps

1. Add a failing test where the upgrade leaves the version unchanged.

## Environment / versions

```text
pdomain-ops 0.12.8, app installed with `uv tool install`
```

## Evidence — reproduction & diagnosis

Read from source only; see Evidence / motivation.

## Root-cause hypotheses (ranked)

1. **(Most likely) The result is never checked** — the route does not read the
   installed version after the upgrade.

## Defects to fix

1. **Constant restart flag** — derive it from the version before and after.

## What is NOT broken (to scope the fix)

- A failed upgrade returns 502, and an editable install returns 409.

## Resolution

_Open._
