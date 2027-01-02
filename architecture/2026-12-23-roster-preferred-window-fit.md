# Accepted preferred-window fit for roster previews — 2026-12-23

## Scope

Adds a small, framework-neutral Python domain projection that flags a scheduled shift when it is not wholly contained in any accepted preferred-availability window for that staff member.

## Rules

- Only accepted requests with kind `preferred` participate. Pending, declined and withdrawn requests do not create a warning.
- A shift is considered within preference when one accepted window contains the complete shift interval. A partial overlap is not treated as a fit.
- All timestamps must be timezone-aware and are normalized to UTC before comparison.
- Records outside the supplied venue are ignored. Duplicate shift identifiers and malformed intervals fail closed.
- The result is advisory only: it never blocks publication, changes a shift, ranks employees, or creates a performance/disciplinary score.
- No accepted preference for a worker means no preference-fit warning; it is not interpreted as consent or unavailability.

## Verification

Focused local run: `python -m unittest -v backend.test_roster_preference_fit` — 7 tests passed.

This is a domain helper only. It is not an HTTP endpoint and must only be called with trusted, already-authorized venue-scoped records. The weekly roster service can adopt the warning as a human-readable review cue in a later increment.
