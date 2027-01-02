# Weekly roster revision contract (development specification)

Status: design increment only; no executable implementation or API exposure is claimed.
Scope: safe manager edits and publication of a venue-scoped weekly roster. Synthetic data only.

## Aggregate identity and revision

- Identify a roster by the server-resolved `venue_id` and the Monday date of its venue-local week.
- Store an integer, monotonically increasing `revision` on the aggregate. A newly created empty roster starts at revision 1.
- Every successful mutation increments the revision exactly once in the same database transaction as its roster changes and audit event.
- A client must send `expected_revision` for every edit or publish. Missing revisions are rejected; stale revisions return a conflict with the current revision, never an implicit overwrite.
- Do not accept a client-supplied venue identifier as authority. Resolve venue membership and manager permission from the authenticated server-side principal on every request.

## Mutation and publication invariants

1. Validate the whole proposed change set before writing: staff membership in this venue, valid station/role assignment, timezone-aware start/end instants, positive duration, and policy for cross-midnight shifts.
2. Detect overlapping assignments for the same worker within the same venue in the transaction, including concurrent requests. If policy permits multiple shifts, enforce the configured minimum rest rule as a separately reviewed venue policy rather than silently assuming one.
3. Enforce station capacity/coverage only where a venue has explicitly configured such constraints. Do not invent a staffing requirement.
4. Commit roster rows, revision increment, actor/timestamp audit record and publication state atomically. Roll back all of them on any failure.
5. Publishing is an explicit manager action against an expected revision. A published snapshot is immutable; subsequent edits create a new draft revision and do not rewrite the prior published snapshot.
6. No guest or employee notifications are sent. Publication is an internal state transition only.

## Read contract

A manager read returns the venue-local week, timezone identifier, revision, draft/published state, and shifts with stable IDs, staff display identifiers, role/station, and explicit UTC instants plus venue-local rendering context. It must not return privileged HR, health, wage, or personal contact fields.

Scheduled shifts are not attendance. Actual presence is derived only from explicit, authorized kiosk clock-in events; absent punch data is `unknown`, not `not working` and never inferred from a scheduled shift.

## Conflict and error semantics

- `401`: no valid authenticated session.
- `403`: authenticated principal lacks manager permission for the resolved venue.
- `404`: roster does not exist in the resolved venue scope.
- `409`: stale expected revision or a conflicting shift assignment; return a machine-readable conflict code, not another venue's data.
- `422`: structurally invalid shift or unsupported timezone/date input.
- `503`: persistence/source unavailable; do not return fabricated empty roster or KPI values.

Error bodies must not disclose whether another venue contains the requested staff or roster identifiers.

## Minimum focused tests before implementation is exposed

- Manager from venue A cannot read, edit, publish, or probe venue B rosters.
- Non-manager cannot mutate; unauthenticated caller cannot read.
- Two writes with the same expected revision: exactly one succeeds and one receives 409.
- A failed transaction leaves shift rows, revision, publication state and audit log unchanged.
- Cross-midnight shifts preserve correct instants and venue-local week membership.
- Published snapshots remain unchanged after later draft edits.
- Scheduled-only staff never appear as clocked in.
- Missing operational sources remain unavailable, distinct from a measured zero.

## Explicit non-goals and release gates

No mobile punches, payroll calculation/export, automated employee scoring, disciplinary action, external notifications, public endpoint, or real employee data. HTTP integration remains blocked until session authentication, CSRF/origin protection for cookie-authenticated mutations, RBAC, server-derived tenant isolation, secret hygiene and the focused negative/concurrency tests are verified. No deployment or additional spending.
