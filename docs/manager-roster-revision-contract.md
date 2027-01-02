# Manager roster revision and publication contract

Status: design contract; not an implemented or exposed API. Synthetic data only.
Scope: one bounded slice of issue #4 — optimistic concurrency for manager roster edits.
Date: 2026-12-20.

## Trust boundary

- Resolve the venue from the authenticated server-side principal and its active venue grant. Never accept a client-supplied venue ID as authority.
- Require a manager/owner role for reads of the full venue roster and for all mutations. Employees must not gain access to other employees' roster records through this contract.
- Keep this contract internal until the Python HTTP application's authentication, CSRF/origin protection, authorization and tenant isolation are implemented and tested. No public route is authorized by this document.

## Revision model

Each venue's roster has a monotonically increasing integer revision, initially 1. A successful mutation increments it exactly once in the same database transaction as the roster change. A revision is scoped to the venue roster, not supplied by the browser as a new value.

A manager mutation must include `expected_revision`. The server:
1. authenticates and authorizes the manager;
2. resolves the venue from the principal;
3. begins a write transaction;
4. reads and locks (or conditionally updates) that venue's current revision;
5. rejects a mismatch with HTTP 409 and returns the current revision, without applying any part of the mutation;
6. validates shift/staff/station references and overlap constraints within that venue;
7. applies the entire change and increments the revision atomically;
8. writes an audit event with actor, venue, timestamp, action and before/after revision;
9. commits, then returns the new revision.

Use a compare-and-swap update equivalent to
`UPDATE roster_revision SET revision = revision + 1 WHERE venue_id = ? AND revision = ?`.
Exactly one concurrent writer with the same expected revision may succeed. A zero-row update is a conflict. Do not retry a stale user edit automatically or silently overwrite the winning edit.

## Suggested versioned contract

- `GET /api/v1/manager/roster?week_start=YYYY-MM-DD` — manager-only, Monday-based venue-local week; response includes `venue_timezone`, `revision`, `week_start`, shifts, staff display identifiers and station labels. Scheduled shifts and actual clock-in events are separate fields; schedule alone never implies presence.
- `PUT /api/v1/manager/roster/draft` — manager-only; requires `expected_revision` and a complete, validated draft operation set. Returns new revision and draft identifier.
- `POST /api/v1/manager/roster/{draft_id}/publish` — manager-only; requires `expected_revision`; publication is atomic and audited. No guest/employee notifications are sent.

A stale revision returns 409 with a machine-readable `revision_conflict` code and current revision only; do not disclose unrelated roster content in the error. Invalid shifts return 422 with field-level errors. Forbidden requests return 403; unauthenticated requests return 401. Missing or unavailable attendance sources must be represented as unavailable, not zero or inferred attendance.

## Scheduling invariants

- Store instants in UTC and retain the venue IANA timezone for interpretation and display.
- Validate local wall times across DST transitions; reject ambiguous/nonexistent times unless the caller supplies an explicit offset/fold resolution.
- Support cross-midnight shifts as one interval with end strictly after start.
- Reject overlapping shifts for the same staff member unless an explicitly modeled, authorized exception exists. Validate station and venue membership server-side.
- Never create clock-in events as a side effect of publishing a scheduled shift. Attendance remains kiosk-originated under the approved boundary.
- Use fictional staff fixtures only. Do not add payroll, health, absence diagnosis, scoring, penalties or mobile punch functionality here.

## Minimum focused tests before implementation can be called safe

1. Manager in venue A cannot read or mutate venue B, even when request bodies contain B identifiers.
2. Non-manager and unauthenticated callers cannot access manager roster operations.
3. Two writers submit the same expected revision concurrently: one commits; one receives 409; no partial second write.
4. A stale revision leaves all shifts and audit records unchanged.
5. Validation failure leaves both roster and revision unchanged.
6. Successful multi-shift publication increments revision once and creates one attributable audit record.
7. Cross-midnight and DST boundary cases preserve correct instants and venue-local dates.
8. Scheduled-only staff remain not-present; missing attendance source remains unavailable.
9. No notification, payment, payroll or external integration is invoked.

## Current implementation boundary and next dependency

The repository README describes the operational KPI slice as framework-neutral and explicitly says there is no public HTTP endpoint; authentication, RBAC, venue resolution and live adapters remain release-gated. This document therefore does not claim an endpoint, persistence model, test execution or deployment exists. Next implementation dependency: inspect the actual `horeca_ops` source on `develop`, locate its persistence/transaction primitives, then implement the revision compare-and-swap and focused concurrency tests in that existing Python domain. Keep `main` unchanged.
