# Weekly roster revision and publication contract

Status: design increment, 2026-12-04. This is a contract for the Python domain/API implementation; it is not evidence that a roster endpoint or database migration exists.

## Scope

Define the concurrency boundary for manager-authorized weekly roster edits and publication. Keep the roster venue-scoped and use fictional staff fixtures only. Attendance remains separate: a scheduled shift never implies that a person is clocked in. No mobile punches, payroll output, employee scoring, or external notifications are in scope.

## Aggregate identity

A roster aggregate is identified by `(venue_id, week_start)`, where `week_start` is the venue-local Monday represented as an ISO date. The server derives `venue_id` from the authenticated manager's authorized session context; clients must not select or override it. Store instants in UTC and retain the venue IANA timezone used to interpret the week and render shift boundaries.

## Revision contract

- Every roster aggregate starts at revision 1.
- Every successful mutation increments the revision exactly once in the same database transaction as its writes and audit event.
- A mutation must include `expected_revision`; missing values are rejected rather than treated as last-write-wins.
- Compare-and-swap is performed in the transaction: update only where venue, week and current revision match the expected revision.
- A mismatch returns a conflict (HTTP 409 at the future HTTP boundary) with the current revision; it must not partially apply edits.
- Publication is a state transition on the same aggregate and uses the same revision check. Publishing does not freeze future revisions unless a separately specified workflow explicitly introduces that rule.
- Retried requests must not create duplicate audit events. If an idempotency key is later added, scope it to the authenticated actor and venue, persist its result transactionally, and reject reuse with a different request body.

## Validation before commit

Validate the complete proposed roster snapshot, not only the changed row:

1. Each staff member and station belongs to the server-resolved venue and is active/assignable.
2. Shift start precedes shift end as instants; support shifts crossing midnight by explicit dated endpoints.
3. Reject overlapping shifts for the same staff member unless a future, explicit business rule permits them.
4. Require valid role/station compatibility where configured; do not infer qualifications.
5. Keep scheduled shifts distinct from clock-in/out events. Actual attendance comes only from authorized kiosk punch records.
6. Use integer minor units for any future money fields; this contract introduces no pay or payroll data.

Any validation or revision failure rolls back shift rows, aggregate revision, publication state and audit event together.

## Authorization and audit

Only an authenticated manager with roster-write permission for the server-derived venue may create, edit or publish. Read access is separately authorized. An actor from another venue must receive a non-disclosing denial; never reveal whether another venue's roster exists.

Append an audit record containing venue, actor, action, week, previous/new revision, server timestamp, and a minimal change summary. Do not put health/absence details or unnecessary personal data in the summary. Audit records are append-only to application roles.

## Minimal acceptance tests for the eventual Python implementation

- Two writers read revision N; writer A commits N+1; writer B with N receives conflict and makes no changes.
- A validation failure leaves revision, shifts and audit count unchanged.
- A cross-venue staff or station identifier is rejected without disclosure.
- An unauthorized/non-manager actor cannot read or mutate manager roster data.
- Publishing with stale revision conflicts; publishing with current revision increments once.
- A cross-midnight shift is represented by explicit dated instants and does not create a false overlap with the following day's shift.
- A scheduled-but-not-punched worker is never counted as actually present.

## Integration boundary

Implement this contract in the existing Python persistence/domain layer once its actual package and transaction conventions are verified. Then expose it only through authenticated, CSRF-protected, venue-authorized routes. Do not add a public endpoint, bypass session authorization, or deploy as part of this design increment.

## Unresolved dependencies

The repository's reachable `develop` README describes the operational KPI slice as framework-neutral and explicitly says there is no public HTTP endpoint. The expected Python package, persistence schema, transaction helper, session/RBAC implementation and audit abstraction were not available at the inspected paths. Resolve those from the actual source tree before coding the compare-and-swap operation; do not invent a parallel storage layer.
