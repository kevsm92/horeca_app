# Employee self-service break read projection — v1

**Status:** domain projection implemented; HTTP/API wiring is not included in this increment.

## Purpose and boundary

`backend/employee_break_read.py` derives a read-only timeline of recorded break intervals for the authenticated employee. The caller must supply a trusted principal and already venue-scoped ledger events. The projection independently filters both `venue_id` and `staff_id`; it never accepts a client-selected employee or venue as authority.

The result includes completed intervals and explicitly open intervals. An open interval has `status: in_progress`, `ended_at: null`, and `duration_seconds: null`; no end time or duration is inferred. Completed durations are elapsed UTC seconds, so daylight-saving transitions do not distort elapsed time. Each interval retains its shift and source-event identifiers.

## Corrections

A timestamp correction is applied only when its decision is `approved` and the decision's venue and request identifiers match the adjustment. Original ledger events remain untouched. The projection marks an interval `correction_status: approved` if either endpoint uses an approved correction. Pending, rejected, missing, or mismatched approval fails closed.

## Query and response constraints

- Authenticated principal with nonblank server-derived venue and staff identities is required.
- Query window must be timezone-aware, positive, and no longer than 93 days.
- `limit` is an integer from 1 through 500; booleans are rejected.
- Events require unique IDs and a trusted shift ID. Break starts/ends are paired within the same shift only.
- Duplicate starts, orphan ends, non-monotonic timestamps, and invalid correction provenance are rejected.
- Foreign-venue and other-employee events are excluded before processing.
- Output is explicitly `own_recorded_breaks_only`; it is not a legal-rest assessment, missed-break detector, payroll calculator, wage adjustment, or disciplinary signal.

## Integration dependencies

Before exposing this projection through an employee portal route, the HTTP adapter must authenticate the session, derive venue/staff identity server-side, load the employee's authorized event ledger and approved corrections, apply CSRF/origin controls for any stateful surrounding workflow, and emit the existing employee self-read audit event only after the authorized read succeeds. No route, database write, mobile punch capability, or live staff data is added here.

## Verification

Focused tests cover own-record scope, foreign-record exclusion, completed and open intervals, shift pairing, approved and unapproved corrections, authentication, window/limit validation, duplicate IDs, and DST elapsed-time behaviour. The full repository CI status remains separately tracked; the existing workflow currently fails during collection in unrelated prototype imports (67 collection errors).
