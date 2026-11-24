# LESSONS - auto-maintained by scripts/lessons.py

> Machine-owned. Do NOT hand-edit. Changes are overwritten on the next `lessons.py` write.
> Canonical state lives in `.specs/lessons.json`. Edit lessons only via the script.
> promote_threshold=2 distinct features · window_days=45 · quarantine_threshold=2

## Confirmed (load these at Plan/Checks)

Corroborated across multiple features. Safe to apply as guidance.

_none_

## Candidates (under observation - do NOT load as guidance yet)

Seen once or not yet corroborated. Tracked, not trusted.

### L-001 - Assert every clause named in a check inside the proof-selected test, including the no-read guard.
- signal: `weak_test` · recurrence: 1 feature(s) · scope: `tests` · harmful: 0
- features: documentador-automatico
- evidence: C1 (tests) (+5 more)
- last seen: 2026-11-24T18:52:50Z

### L-002 - Keep a per-run skip set for files rejected twice so later proposals cannot revive them or erase their rejection.
- signal: `ac_gap` · recurrence: 1 feature(s) · scope: `agente` · harmful: 0
- features: documentador-automatico
- evidence: src/agente.py:147 (agente)
- last seen: 2026-11-24T18:52:50Z

### L-003 - Reset validation failure state on a successful proposal so the next candidate in the same file gets its own retry.
- signal: `ac_gap` · recurrence: 1 feature(s) · scope: `tools` · harmful: 0
- features: documentador-automatico
- evidence: src/tools.py:86 (tools)
- last seen: 2026-11-24T18:52:50Z

## Quarantined (failed when applied - ignore)

A confirmed lesson that recurred alongside failure. Kept for the maintainer to review.

_none_
