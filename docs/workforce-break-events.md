# Workforce break-event contract (design increment)

Status: proposed domain contract; not an enabled payroll or attendance integration.
Scope: synthetic-data workforce foundations. This document defines a minimal append-only break event model for later Python implementation.

## Purpose and boundaries

Record an employee's explicitly initiated break start and end against an already verified venue shift. A scheduled shift is not evidence that a person is present or on break. This is not continuous monitoring, location tracking, productivity scoring, payroll calculation, or an automatic disciplinary system. No mobile punch flow is introduced; any eventual physical interaction remains subject to the approved venue kiosk boundary.

## Event envelope

Each event contains:
- `event_id`: server-generated immutable identifier.
- `venue_id`, `employee_id`, `shift_id`: resolved by the authenticated server-side context and validated against the same venue.
- `kind`: `break_started` or `break_ended`.
- `occurred_at`: server-recorded timezone-aware timestamp; clients cannot backdate or supply authoritative event time.
- `recorded_at`: server persistence timestamp.
- `actor_id`: authenticated actor; employee self-action or specifically authorized manager correction.
- `source`: controlled value such as `venue_kiosk` or `manager_correction`.
- `correction_of`: optional reference to a prior event; corrections append a new event and never rewrite history.
- `reason`: required for manager corrections, with no free-form medical details.

Do not store absence diagnoses or infer why a break was missed.

## State and invariants

The current break state is a projection over the append-only event stream, not a mutable authoritative flag.

1. A break can start only for a valid, active shift belonging to the same employee and venue.
2. An employee may have at most one open break per shift. A second start is rejected as a conflict.
3. An end requires exactly one preceding unmatched start for that shift. An unmatched end is rejected.
4. Event ordering is checked server-side; an end cannot precede its start. Timestamps are timezone-aware and persisted in UTC while preserving the venue timezone for display.
5. Concurrent start/end requests must serialize per shift (database transaction plus uniqueness/locking strategy); retries use an idempotency key scoped to actor, venue and operation.
6. Manager corrections require a separate permission, reason, audit record and employee-visible correction history. They cannot silently transform missing data into a completed break.
7. Break duration and compliance flags are derived facts for human review only. No automatic wage deduction, penalty, or legal-compliance conclusion is produced.

## Suggested SQLite persistence

Use an append-only `workforce_break_events` table with a unique `event_id`, foreign keys to venue/employee/shift, a constrained `kind`, UTC timestamps, actor/source fields, optional correction reference, and an idempotency key unique within its venue/actor scope. Index by `(venue_id, shift_id, occurred_at)`. Enforce same-venue relationships in the write transaction, not by trusting client-supplied identifiers. A transactionally maintained projection may accelerate reads but must be rebuildable from events.

## Authorization and privacy gates

- Derive venue and employee identity from the authenticated session; never accept venue scope as authority from request JSON.
- Employees may read their own break events; managers require an explicit venue-scoped workforce permission.
- Keep HR-sensitive absence data in a separate permission domain.
- Minimize retention to a documented, legally reviewed period; expose correction history and a route to challenge inaccurate records.
- Audit reads of privileged workforce records. Do not expose employee events in public endpoints.
- Keep the interface offline/local until authentication, CSRF, tenant isolation, RBAC, secret hygiene and relevant tests are verified.

## Focused acceptance tests for implementation

- Valid start then end produces one closed interval with exact UTC timestamps.
- Duplicate start, unmatched end and end-before-start are rejected without changing the event log.
- Two concurrent starts for one shift yield exactly one accepted event.
- A different venue cannot read or append to the shift, even when it knows employee and shift identifiers.
- A scheduled but not clocked-in employee cannot be treated as actually present.
- An employee cannot read another employee's events; a manager without workforce permission is denied.
- Idempotent retry returns the original result and creates no duplicate event.
- Manager correction appends provenance and leaves original events intact.
- Naive timestamps, client-supplied authoritative event time, invalid source values and diagnosis-like reason fields are rejected or excluded.

## Implementation dependency

Before implementation, inspect the current develop tree for any existing break/time-event model and reuse it rather than introducing a parallel schema. Then implement the append-only Python domain slice and focused SQLite concurrency/tenant tests. This document alone does not establish that the feature is implemented or legally compliant.
