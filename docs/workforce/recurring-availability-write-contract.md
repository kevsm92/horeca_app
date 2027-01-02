# Workforce recurring availability — write contract (2026-12-22)

Status: design increment only. The repository's currently reachable `develop` snapshot exposes a framework-neutral Python package and no verified authenticated HTTP application. The latest named hourly work branch is `hourly/2026-12-22-recurring-availability-self-read`; its read implementation could not be located through the available file API. This document therefore does not claim that self-read or write behavior is merged, executable, or deployed.

## Scope

Specify the next distinct workforce feature after recurring-availability self-read/withdrawal work: a staff member's **submission of a recurring availability pattern** for manager consideration. It is a preference, not a shift, promise of hours, attendance event, or contractual change.

## Command contract

A future authenticated application may expose a versioned command equivalent to:

- `POST /api/v1/me/availability-patterns`
- `GET /api/v1/me/availability-patterns` (read path remains separately scoped)
- `POST /api/v1/me/availability-patterns/{pattern_id}/withdrawals`

The server derives `venue_id` and `staff_id` exclusively from the authenticated principal. The request must not accept either identifier as an authority-bearing field.

A submission contains:
- client-generated idempotency key (opaque, bounded length);
- effective-from local date;
- optional effective-until local date, strictly later than effective-from;
- IANA venue timezone resolved by the server, not trusted from the client;
- one or more weekday intervals, using local wall-clock times;
- explicit availability kind: `available` or `unavailable`;
- optional short note, length-limited and treated as untrusted text;
- expected aggregate revision for replacement/amendment operations.

Intervals must have start before end, must not overlap within the same weekday/kind, and must be bounded to one local calendar day. Overnight availability is represented as two explicit intervals across adjacent weekdays; do not silently infer DST behavior. Empty patterns are rejected. Duplicate weekdays/intervals are normalized deterministically before persistence.

## State and semantics

States: `submitted`, `withdrawn`, `superseded`. Submission is append-only in intent: edits create a new revision linked to the prior revision; they do not rewrite history. Withdrawal records actor, server timestamp, reason code (optional), and the revision withdrawn. A withdrawn or superseded revision remains auditable and is never silently reactivated.

Availability preferences are advisory inputs for roster planning. They must not automatically create, alter, publish, or cancel shifts, and must not trigger disciplinary or pay outcomes. Managers see them only within their authorized venue and workforce-planning role. Staff can read their own submissions and withdrawal state.

## Concurrency and idempotency

- Enforce a unique key on (venue, staff, idempotency key); same key + same canonical payload returns the original result, same key + different payload returns conflict.
- Compare expected revision under the same database transaction as insertion.
- A stale revision returns conflict without writing.
- Enforce venue/staff ownership in every read and write query, not only in route middleware.
- Persist the immutable event and current projection atomically; rollback both on any failure.
- Use server-generated UTC event timestamps and preserve the venue timezone identifier for interpreting local recurrence dates/times.

## Privacy and authorization gates

- No public endpoint until session authentication, CSRF/origin defense for cookie sessions, route-level authorization, server-derived venue membership, tenant-isolation negative tests, secret hygiene, and throttling are verified.
- Staff may submit/read/withdraw only their own patterns. Managers may read patterns for staff in their venue only with an explicit roster-management permission. Manager edits on behalf of staff require a separately audited, explicitly authorized workflow; not part of this scope.
- Notes are optional, short, and must not solicit medical diagnoses or protected/sensitive details. Do not infer sickness, disability, family status, or reliability from availability.
- Retention, employee transparency, correction/appeal and applicable Belgian employment/GDPR review are prerequisites before real staff data.

## Focused acceptance-test matrix (required before implementation is considered complete)

1. Authenticated staff A can submit a valid pattern; unauthenticated request is rejected.
2. Staff A cannot submit for or read staff B by changing identifiers or resource IDs.
3. Venue A manager cannot read venue B patterns; missing permission is denied.
4. Same idempotency key and canonical payload creates one revision; changed payload with same key conflicts.
5. Two concurrent submissions against one expected revision yield exactly one success and one stale-revision conflict.
6. Invalid date ranges, empty patterns, zero/negative intervals, overlaps, malformed weekdays and oversized notes are rejected without writes.
7. DST transition dates retain local wall-clock intent and venue timezone; no implicit UTC offset is guessed.
8. Withdrawal is append-only, idempotent, and cannot withdraw a different staff member's revision.
9. Superseded/withdrawn preferences never appear as active without an explicit new submission.
10. No submission changes roster shifts, attendance, time punches, pay, or employee status.

## Implementation boundary and next dependency

This increment is a contract, not executable code. Before implementation, recover and inspect the actual latest `develop` tree and the recurring-availability branch diff, then reuse the existing persistence conventions. Implement the transaction/revision core and focused tests first; only add HTTP routes after all security gates above are demonstrated. Keep all fixtures fictional and all integrations offline.
