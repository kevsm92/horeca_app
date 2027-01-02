# 2026-12-31 — Manager break-correction decision history read model

## Increment

Add a bounded, deterministic, manager-only read projection over the existing append-only `break_correction_decisions` ledger. The existing decision transaction writes immutable review provenance; this increment makes that history readable without exposing free-text notes or raw payloads.

## Contract

- Authentication, manager/owner role, and venue are required; venue scope is derived from the trusted principal.
- Query filters by the principal's venue only. No caller-supplied venue selector exists.
- Results are ordered newest-first by `(decided_at, request_id, revision)`.
- Page size is an integer from 1 to 100. The query fetches one extra row to determine whether another page exists.
- Continuation cursor contains the exact last-row tuple and uses a strict tuple comparison to avoid duplicates between pages.
- Only minimal provenance is returned: request ID, revision, actor ID, action, decision timestamp and event ID. Free-text manager notes and stored JSON payloads are not exposed by this projection.
- The response explicitly states that source attendance was not mutated. This is a read-only projection; no correction is applied to kiosk events, timesheets or payroll.

## Focused tests

`pytest -q tests/test_manager_break_correction_history.py`: **7 passed** in an isolated SQLite fixture matching the persisted decision table contract.

Coverage: venue isolation, omission of free-text/payload, stable ordering, continuation without duplicates, authentication/role/venue denial, invalid limit/cursor rejection, and timezone-aware cursor validation.

The test fixture exercises the new read model against the existing table shape. It does not replace full repository integration testing, migration/bootstrap verification, HTTP/session/CSRF testing, or concurrency tests on the full application.

## Integration gates

- Wire into an authenticated manager route only after the existing HTTP/session/CSRF/RBAC gates are verified.
- Ensure the migration/bootstrap path has installed `break_correction_decisions`.
- Add employee-owned self-read separately if the employee portal requires decision visibility; do not broaden this manager projection.
- Run the full Python CI suite on the exact candidate `develop` head before release. No production data, payroll output, notifications, or attendance mutation is involved.
