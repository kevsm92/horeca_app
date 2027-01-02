# Weekly roster mutation contract (draft, synthetic-data only)

Status: design contract; not an enabled HTTP API. The current repository README describes the operational KPI slice as framework-neutral and explicitly release-gated from public HTTP exposure. This document does not claim that authentication, RBAC, persistence, or a roster write route exists.

## Scope

Define the minimum safe semantics for manager-authorized create, edit, and publish operations on a venue's weekly roster. Attendance remains separate: a scheduled shift never implies that a worker is present. Kiosk-only clock events remain the source of actual attendance; this contract does not add mobile punches.

## Identity and time

- Resolve the venue from the authenticated server-side principal and its active venue membership. Ignore any client-supplied venue identifier for authorization.
- Identify a roster by immutable ID, venue ID, and local week start (Monday) interpreted in the venue's IANA timezone.
- Store shift instants as timezone-aware UTC instants and retain the venue timezone used to interpret the local schedule. Reject nonexistent local wall times; require an explicit offset/fold choice for ambiguous DST times.
- A shift has stable ID, staff ID, role/station assignment, start and end instants, and lifecycle state. Cross-midnight shifts are valid when end is after start. Zero/negative duration is invalid.

## Revision and publication semantics

Every roster aggregate has a monotonically increasing integer revision. A read returns the revision and whether the snapshot is draft or published.

Every mutation must supply its base revision (expected_revision). In one database transaction:

1. Authenticate the principal and authorize the manager role for the server-resolved venue.
2. Load the venue-scoped roster and compare expected_revision with the current revision.
3. Validate all changed shift references and constraints against the same venue.
4. Apply the mutation, increment revision exactly once, and append an audit event containing actor ID, venue ID, roster ID, previous/new revision, operation, timestamp, and changed field names (not secrets).
5. Commit atomically.

A mismatch returns a conflict (HTTP 409 at a future API boundary) with the current revision; never silently overwrite or auto-merge. Publication is a separate revisioned mutation and records publisher and publication timestamp. Editing a published roster must create a new draft revision or explicitly transition it to draft; it must not rewrite the published snapshot in place.

## Validation invariants

- Staff and station IDs must belong to the same venue.
- Start/end must be valid timezone-aware instants; duration must be positive and within venue-configured policy limits.
- Detect overlapping shifts for the same worker, including cross-midnight overlaps, across the affected week boundary. Reject by default; any future override must be explicit, permissioned, reasoned, and audited.
- Do not infer attendance, break compliance, lateness, or absence from a schedule.
- Do not add employee scoring, automatic sanctions, wage deductions, or health diagnosis fields.
- Never send guest/employee notifications as a side effect. A future notification adapter must remain a separately authorized mock until explicitly approved.

## Error contract for a future authenticated API

| Condition | Result | Mutation |
|---|---|---|
| Missing/invalid session | 401 | none |
| Authenticated but not roster manager for venue | 403 | none |
| Roster/staff/station outside resolved venue | 404 (non-disclosing) | none |
| Stale expected revision | 409 with current revision | none |
| Invalid time, overlap, or invalid reference | 422 with field errors | none |
| Storage/transaction failure | 503 or safe generic 500 | rolled back |

Responses must not disclose whether an out-of-venue staff or station identifier exists.

## Minimal acceptance tests required before implementation is exposed

1. Manager can create a draft shift for a venue-owned fictional worker and station.
2. Non-manager cannot create, edit, or publish; no rows or audit events are written.
3. A manager from venue A cannot read or mutate venue B's roster, including by guessing IDs.
4. Two writers using the same revision: exactly one succeeds; the other receives conflict and cannot overwrite the first.
5. Invalid/overlapping/cross-venue shifts fail atomically with no revision increment.
6. Cross-midnight shifts and DST ambiguous/nonexistent local times follow the rules above.
7. Publish records actor/time and increments revision; stale publish conflicts.
8. Scheduled shifts do not change actual clock-in status.
9. Audit events are append-only and identify the exact revision transition.
10. No notification, payroll, payment, or external integration is invoked.

## Implementation boundary

Implement this contract only inside the existing Python persistence/authentication architecture after those modules and their transaction boundaries have been inspected. Keep the application offline/local until authenticated route authorization, CSRF/session protections, venue isolation, secret hygiene, and focused tests are verified. Use fictional staff and venues exclusively. No paid dependencies, external accounts, production data, or deployment are authorized by this design.