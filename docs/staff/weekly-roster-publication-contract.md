# Weekly roster publication contract (v1)

**Status:** implementation contract; not an enabled HTTP API.  
**Scope:** manager-authorized create/edit/publish lifecycle for one venue-scoped weekly roster.  
**Data policy:** fictional records only until authentication, authorization, privacy and retention controls are verified.

## Trust boundary

- Resolve the venue exclusively from the authenticated server-side session. Never accept a client-supplied venue identifier as authority.
- Require an authenticated manager permission scoped to that venue for every read or write. Staff self-service reads must be separately authorized to the employee's own records.
- Do not expose a public route until session security, CSRF/origin protection, RBAC, tenant isolation, secret hygiene and negative tests are verified.
- Keep attendance distinct from scheduling. A published shift is planned work, never evidence that a person clocked in.
- Do not add mobile punches. Attendance remains within the approved kiosk-only boundary.

## Resource and revision model

A roster is keyed by `(venue_id, week_start_local_date)`, where the week starts Monday in the venue's configured IANA timezone.

A roster has:
- stable opaque `roster_id`;
- `venue_id` derived by the server;
- `week_start` (local ISO date) and `timezone` (IANA identifier);
- monotonically increasing integer `revision`;
- `status`: `draft` or `published`;
- `updated_at` and `updated_by` audit provenance.

Each shift has a stable opaque ID, staff ID, role/station assignment, start and end instants with explicit offsets, and an optional operational note that must not contain health or other sensitive HR data. Cross-midnight shifts are represented by an end instant on the following local date; reject non-positive duration and invalid timezone conversions.

## Proposed versioned operations

These are contract proposals, not currently verified routes:

- `GET /api/v1/rosters/{week_start}`: manager-only roster for the session venue, including revision and source timestamp.
- `PUT /api/v1/rosters/{week_start}`: create or replace a draft using `expected_revision` (zero only for first creation).
- `POST /api/v1/rosters/{week_start}/publish`: publish using `expected_revision`; publication is an explicit manager action.

All successful writes return the new revision. A stale revision returns `409 revision_conflict` with no partial mutation. Invalid shift overlaps, unknown staff, staff from another venue, invalid stations, or malformed time ranges return a validation error and leave the stored roster unchanged.

## Transactional invariants

1. Read the current revision and validate all proposed shifts inside one database transaction.
2. Enforce venue ownership for roster, staff and station references in the database query and write path.
3. Reject overlapping shifts for the same staff member within the venue, including cross-midnight overlaps. Do not silently move or trim shifts.
4. Validate station/role compatibility against the venue's configured assignments; never infer or grant permissions from a shift.
5. On publish, atomically persist the new revision, publication status and append-only audit event. A retry with an old revision must conflict rather than duplicate publication.
6. Keep previous published snapshots/audit history; subsequent edits create a new draft revision and do not rewrite historical publication records.
7. Do not send employee notifications or external messages. A later notification adapter must remain simulated unless separately approved.
8. Return no payroll rates, absence reasons, health data or unrelated personnel-file fields in the roster response.

## Minimal acceptance tests before implementation

- Manager in venue A can read and write only venue A; venue B identifiers supplied in payloads are rejected.
- Unauthenticated, staff-role and revoked-session write attempts are denied.
- Two concurrent writes with the same expected revision yield exactly one success and one conflict.
- A repeated publish request with a stale revision cannot create a second publication event.
- Same-staff overlapping shifts are rejected, including a shift crossing midnight; non-overlapping adjacent shifts are accepted.
- Unknown staff/station and cross-venue references are rejected without partial writes.
- Scheduled status never changes actual clock-in/presence metrics.
- Audit records retain actor, venue, action, revision and server timestamp without sensitive notes.
- Tests use fictional workers and a temporary SQLite database only.

## Implementation gate and dependency

The currently inspected develop `README.md` documents the operational KPI slice as framework-neutral and explicitly says no public HTTP endpoint exists. The repository's Python source tree and test harness were not discoverable through the available file reads in this run. Therefore this contract is a bounded architecture increment, not a claim that the roster API, persistence, authorization or tests have been implemented. Before coding the endpoint, inspect the latest Python package, migrations and test commands on `develop`, then reuse the existing storage and authentication design rather than introducing a parallel stack.
