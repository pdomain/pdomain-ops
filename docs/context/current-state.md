---
Status: active
Owner: CT
Created: 2026-07-13
Last verified: 2026-12-29
Kind: context
---

# Current state

Version 0.12.9 was released on 2026-12-29 and is on the package index. Its
in-app update check works: it reads index links that carry a hash and asks the
live index. Checked the same day against the public index.

CUDA probe acceptance and weekly dep-refresh auto-land are still open in this repository.

Book-contracts extraction still needs evidence.

Accepted production-corpus quality and a usable layout model are still open.

## Agent Index

- **Kind:** context
- **Status:** active
- **Last verified:** 2026-12-29
- **Read when:** starting work that depends on current repository documentation.
- **Search terms:** current state, remaining work, open issues, layout review, roadmap.

## Remaining work

These reports are still open in this repository.

- The CUDA probe reports a failed memory query, or 0 MiB free, as unavailable (`9594e32`). The hardware scan runs once per listing (`851d1dc`, checked by `e879976`). Full-GPU acceptance tests are unrun. [The device probe raises instead of reporting when the GPU is full](../issues/2026-09-13-gpu-probe-fails-when-the-card-is-full.md)
- Weekly dep-refresh auto-land is still open. A 2026-11-07 GitHub check found master unprotected and thirteen `dep-refresh/*` branches. It also found nine open PRs. Do not recreate the deleted workflows. Closing or replacing the issue needs an owner decision. [Weekly dep-refresh cannot auto-land in this repo](../issues/2026-08-08-dep-refresh-cannot-auto-land.md)
- `POST /api/suite/update` asks for a restart even when the upgrade changed nothing. [The update route asks for a restart when the upgrade changed nothing](../issues/2026-12-29-update-post-reports-restart-when-nothing-changed.md)
- `bootstrap_spa` lets an environment variable beat an explicit `--port`, and its port probe does not hold the port. [`bootstrap_spa` ignores an explicit port](../issues/2026-12-29-explicit-port-loses-to-env-var-and-probe-does-not-hold-the-port.md)

Book-contracts extraction still needs evidence for data rescue, digest compatibility of stored artifacts, and repository retirement.

The package move and checked consumer repoints exist. [Extract Book Contracts and Retire the pd- Repos](../plans/2026-09-01-extract-book-contracts-and-retire-pd-repos.md)

Accepted production-corpus quality and a usable layout model are still open. They are owned by source-data and training.

The [roadmap](intent-map.md) names the repository for each remaining bet.

Every proved page's composed alignment is still ambiguous, changed, or exhausted. [Layout review](../architecture/layout-review.md)

The current gate is `just ci` (`just check` runs the same gate). It runs setup,
pre-commit, ruff, basedpyright, pytest (with `pytest-timeout` at 120 s and CPU
gating via `_wait-cpu`), package build, the Agent Practice Docs strict check,
and the Agent Practice Sprawl check in observe mode. The 2026-12-15 run passed
554 tests and skipped one, because Modal is absent. The gate does not establish
real GPU behavior or every consumer's gate.

On 2026-12-29 the Sprawl check at v0.12.9 reported 14 failures. Observe mode
does not block on them. Two modules exceed the 2,500-line hard limit:
`pdomain_ops.suite` at 2,903 source lines and `scripts` at 2,523. Ten come from
the vendored `agent_verify/check.py`. The other two are line budgets for `tests`
and for unassigned files. Six modules still have an empty `owns` charter.
Splitting the modules and writing the charters remain follow-up work for the
division lead or owner.

Deferred, blocked, and rejected bets stay in the [roadmap](intent-map.md).

Remote Modal and shared-container batch dispatch stay deferred there.

## Shipped behavior

- [Layout review](../architecture/layout-review.md), including F2 and Gutenberg hints, contracts `v0.3.0` alignment, source tabs, and the nine-page proof
- [Batched OCR dispatch](../architecture/batched-ocr-dispatch.md)
- [Page lifecycle and storage](../architecture/page-lifecycle-and-storage.md)
- [Shared suite services](../architecture/suite-services.md), including the update check, shared OCR component ownership tracking, Windows startup and registration fixes, and `LocalFsStorage` root-containment checks
- [Shared paths and DocTR export manifests](../architecture/shared-paths-and-export-manifest.md)
- [Book contracts package boundary](../architecture/book-contracts-boundary.md), including dependency direction, structural protocols and the image-provider seam
- Strict type checking with no baseline file: [lint deviations](../process/lint-deviations.md)

On 2026-11-12 the layout-review commits cited in that architecture doc were ancestors of the sibling masters.

On 2026-11-13, the inspected labeler, source-data and training checkouts all
declared `pdomain-book-contracts>=0.3.1`. On 2026-12-29, this repository
declares `pdomain-book-contracts>=0.3.1` and `pdomain-book-tools>=0.31.3`
(single OpenCV package, `9df0488`) in `pyproject.toml`. These are source
declarations, not verification of deployed consumer versions.

The module-layout spec and superseded predictor/GPU handoffs are retired in
the [decision log](decisions.md). The extraction plan remains partial, and
the GPU and dep-refresh issues retain their acceptance or owner-decision requirements.

Governed reports under [the issue index](../issues/README.md) are the work tracker. GitHub Issues is not.
