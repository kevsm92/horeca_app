# 2026-12-22 — roster conflict implementation inventory

## Scope

A focused source review of the current `develop` branch after the weekly-roster and workforce increments. This is an implementation inventory, not a new conflict algorithm.

## Verified existing implementations

- `backend/roster_conflicts.py` exposes a venue-filtered preview. It validates aware positive intervals, rejects duplicate IDs, normalizes comparisons to UTC, and returns deterministic same-staff overlap pairs.
- `backend/test_roster_conflicts.py` covers overlap versus touching boundaries, venue/staff separation, invalid intervals, duplicate IDs and naive timestamps.
- `backend/roster_shift_conflicts.py` is a separate candidate-versus-existing guard. It parses offset-bearing ISO timestamps, uses half-open intervals, excludes the candidate's own ID, rejects mixed-venue input and caps duration at 24 hours.
- The manager roster and revision modules are separate concerns; conflict preview alone is not authorization, publication, transaction locking or a revision check.

## Finding

There are already two overlapping conflict implementations with different input contracts and policies. A third helper would increase ambiguity and create drift. The attempted duplicate `horeca_ops/shift_rules.py` and its test were therefore removed immediately; neither remains in the final tree.

## Follow-up decision

Before adding more roster conflict code, select one canonical boundary and adapt callers through explicit input adapters. Preserve these invariants:

1. Venue identity is resolved by trusted server-side context; caller-supplied venue IDs are not authorization.
2. Same employee conflicts use half-open intervals and compare instants, including DST-offset changes.
3. Invalid, naive, non-positive or out-of-policy shifts fail closed.
4. Preview results do not authorize persistence. Save/publish still requires manager RBAC, expected revision, transaction-level conflict recheck and an audit event.
5. Tests must cover cross-midnight shifts, offset changes, adjacent intervals, duplicate IDs and cross-venue attempts.

No legal working-time limit is asserted here. Belgian statutory/sector rest and working-time validation remains a separately researched and human-reviewed requirement before enforcement.

## Verification and limits

The two existing source modules and the existing `backend/test_roster_conflicts.py` were read from `develop`. This review did not execute the repository-wide suite or establish that all roster callers use either implementation. No production data, external services or paid dependencies were used.
