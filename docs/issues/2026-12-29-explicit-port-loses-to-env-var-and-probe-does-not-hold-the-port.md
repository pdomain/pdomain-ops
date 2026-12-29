---
Status: active
Owner: CT
Created: 2026-12-29
Last verified: 2026-12-29
Kind: issue
Level: I1
---

# `bootstrap_spa` ignores an explicit port, and the port probe does not hold the port

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-29
- **Resolution:** Open
- **Issue type:** Bug
- **Priority:** P2
- **Area:** suite port selection
- **Triage:** Accepted
- **Affected version:** pdomain-ops 0.12.9 (`d67510f`)
- **Parent:** None
- **Children:** None
- **Blocked by:** None
- **Blocks:** None
- **Read when:** changing `bootstrap_spa`, `find_available_port` or
  `run_windowed`, or when an app starts on a port the user did not ask for.
- **Search terms:** port selection, --port ignored, port_env, EADDRINUSE,
  TIME_WAIT, bootstrap_spa, find_available_port, held socket.
- **Relates to:** [Dynamic-port SPA bootstrap](../usage/dynamic-port-bootstrap.md)

## Summary

`bootstrap_spa` has two bugs. When a caller passes `port_env`, the environment
variable beats an explicit `--port`. The probe also closes its socket before the
app binds, so another process can take the port in between.

Both were found on 2026-11-14 while fixing the OCR GUI. Its handoff
(`2026-11-15-005406-install-tests-port-fix-walkthrough-tts.md`, now only in
the `pdomain-ocr-simple-gui` history) said the sibling repositories were not
fixed. The report was never filed here.

## Outcome / acceptance criteria

- A caller can pass an explicit port that beats the environment variable.
  The environment variable still beats the default.
- The suite helper can return a bound, listening socket that the caller hands
  to uvicorn. The registered and printed port is the one held.
- A port left in `TIME_WAIT` by a server that just stopped is still usable on
  Linux.
- A log line says so when the app starts on a different port than requested.

## Evidence / motivation

Reproduced on 2026-12-29 on Linux against the real `bootstrap.py` and
`ports.py` at `d67510f`. The registry call was replaced with a stub.

## Dependencies

- None. `pdomain-ocr-trainer-spa` has its own issue for its caller and needs
  this fix first.

## Next steps

1. Decide the new signature. `bootstrap_spa` cannot tell a default from an
   explicit port today, because callers pass both as `preferred`.
2. Move the held-socket code from the GUI
   (`src/pdomain_ocr_simple_gui/desktop_shell/ports.py`, commits `264c27e` and
   `0becf88`) into this package, with tests.
3. Decide whether an explicit port that is busy should fail or move up with a
   log line. The GUI chose to move up.

## Environment / versions

```text
pdomain-ops 0.12.9, Linux
```

## Evidence — reproduction & diagnosis

### 1. The environment variable beats the explicit port

```text
PD_OCR_TRAINER_SPA_PORT=57947
bootstrap_spa(preferred=9555, port_env="PD_OCR_TRAINER_SPA_PORT") -> 57947
```

`bootstrap_spa` reads `port_env` after it sets `start_port = preferred`, and
overwrites it.

### 2. The probe does not reserve the port

```text
find_available_port(57947) -> 57947, then a rival binds it
bind by the caller: [Errno 98] Address already in use
```

`find_available_port` closes the probe socket before it returns. Its docstring
calls the race acceptable because the app can retry. `bootstrap_spa` has
already registered and printed the port by then, and no caller retries.

### 3. A port that uvicorn could use is skipped

```text
server on 37059 stops -> find_available_port(37059) gives 37060
bind with SO_REUSEADDR on 37059 succeeds
```

The probe sets `SO_REUSEADDR` to 0, so a port in `TIME_WAIT` looks busy.
A quick restart moves the app to the next port, and nothing is logged.

### 4. The desktop shell uses the same probe

`run_windowed` in `pdomain_ops/desktop.py` calls `find_available_port` through
`_default_resolve_port`. Read from source, not reproduced.

## Root-cause hypotheses (ranked)

1. **(Confirmed) The API returns a number, not a socket.** The port cannot be
   held between the probe and the bind.
2. **(Confirmed) One `preferred` argument carries two meanings.** It holds both
   the default and the explicit choice.

## Defects to fix

1. **The environment variable overrides an explicit port.** (Primary)
2. **The probe releases the port before the app binds it.**
3. **The probe treats `TIME_WAIT` as busy, and the move to another port is
   not logged.**

## What is NOT broken (to scope the fix)

- The OCR GUI selects and holds its own port, so it has neither bug.
- `pdomain-ocr-labeler-spa` handles an explicit port itself and does not pass it
  to `bootstrap_spa`. It still has the probe race.
- `pdomain-prep-for-pgdp` picks its own start port first and passes no
  `port_env`, so an explicit port wins there. It still has the probe race.

## Resolution

_Open._
