# 2026-12-20 — Break interval DST implementation reconciliation

## Scope

Reconcile the DST design note with the current `develop` source. This is a source-inspection record only; it does not claim a test execution or production readiness.

## Verified source state

At `develop` head `77ef7338ad2e8303690ab1df09619c804e53ed1c`:

- `backend/workforce_break_intervals.py` validates timezone-aware event timestamps and normalizes each timestamp with `astimezone(timezone.utc)` before per-employee/shift chronology checks.
- Active starts, completed interval endpoints and open interval starts are stored as UTC instants.
- Completed duration is computed from those normalized instants.
- Output ordering uses UTC start instant, then employee ID, then shift ID.
- `backend/test_workforce_break_intervals.py` contains Europe/Brussels `ZoneInfo` regression cases for the 2026 spring-forward transition (60 elapsed minutes across 01:30 to 03:30 local) and autumn fallback (60 elapsed minutes between the two 02:30 occurrences), plus UTC output normalization.

The source therefore already implements the narrow DST instant-semantics change described in `architecture/2026-12-20-break-interval-dst-instant-semantics.md`. The latter note's phrase “next code change” is stale relative to this inspected head.

## Verification boundary

The GitHub file inspection verifies the source and test definitions, not their execution. No local checkout or executable test environment was available in this run, and no CI run for this exact head was verified. Do not mark the DST regression suite as passed on the basis of source inspection alone.

## Preserved safety boundary

This projection remains a read-model helper. Callers must authorize and venue-filter events before projection. It does not provide an HTTP endpoint, kiosk authentication, durable append-only event storage, manager correction persistence, payroll calculation, wage deductions, or legal compliance certification. Open intervals remain unresolved rather than being auto-closed.

## Next dependency

Run `backend/test_workforce_break_intervals.py` against this exact head in the repository's supported test environment and record the actual result. Separately verify the authenticated kiosk/manager write boundary and transactional event persistence before enabling any break-event writes.

Synthetic-only; €0; no external communications, payments, deployment, or real staff data.
