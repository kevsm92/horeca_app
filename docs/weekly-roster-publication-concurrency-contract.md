# Weekly roster publication: revision and concurrency contract

Status: design contract only. The current verified `develop` checkout exposed by this run contains the repository README but the expected Python source paths were not retrievable. This document does not claim that roster persistence, authentication, or an API exists.

## Scope

Define the server-side contract for a manager publishing a weekly roster. This is separate from editing a local draft and from attendance/punch events. It must not create mobile punch capability.

## Required invariants

1. A roster belongs to exactly one venue and one ISO week (Monday start), interpreted in that venue's configured IANA timezone.
2. Every saved draft has a monotonically increasing integer revision. A mutation supplies the revision it read (`expected_revision`).
3. A publish operation is a single database transaction: compare the expected revision, validate all shifts, write the published snapshot, increment revision, and append an audit event. Any failure rolls back all effects.
4. A stale revision returns a conflict (HTTP 409 when exposed over HTTP) with the current revision; never silently overwrite another manager's edits.
5. The actor's venue and role are resolved from the authenticated server-side session. Never accept a client-supplied venue as authority.
6. Shift intervals are stored as timezone-aware instants (UTC) plus the venue timezone context used for display. Validate end-after-start and handle cross-midnight shifts explicitly.
7. Within a venue, a staff member cannot have overlapping published shifts unless a documented, authorized exception policy explicitly permits it. Detect overlaps using instants, not formatted local strings.
8. Publishing is idempotent for a request identifier: retrying the same accepted request must not publish twice or duplicate audit events. Reusing the identifier with a different payload is rejected.
9. Scheduled shifts never imply attendance. Actual presence is derived only from authorized kiosk punch events; the roster read model keeps these facts separate.
10. No guest/staff communications, payroll submission, wage adjustment, or disciplinary action is triggered by publication.

## Minimal data shape

- `venue_id`, `week_start_date`, `revision`, `status` (draft/published), `updated_at`
- Shift: stable ID, staff ID, station/role reference, start instant, end instant, optional break plan, revision
- Audit event: actor ID, venue ID, action, roster ID, prior/new revision, request ID, server timestamp
- Publication snapshot: immutable roster revision and publication timestamp

Names and personal data should be fetched only for authorized venue staff and only for the manager view; fixtures must remain fictional.

## Mutation algorithm

Within one transaction:
1. Resolve actor, venue, and manager permission from trusted session context.
2. Lock the roster row (or use an atomic conditional update) for the venue/week.
3. Reject if current revision differs from `expected_revision`.
4. Validate staff membership, station membership, shift intervals, cross-midnight representation, and overlap constraints.
5. Apply draft changes; increment revision using a conditional write.
6. If publishing, persist an immutable snapshot for that exact revision and set published status.
7. Append the audit event and idempotency record.
8. Commit; otherwise roll back.

For SQLite, use an explicit write transaction (`BEGIN IMMEDIATE`) and a conditional update such as `UPDATE ... WHERE revision = ?`; verify exactly one row changed. Do not rely on an application-level read-then-write check alone.

## Focused acceptance tests required before implementation is considered verified

- Two managers read revision N; first publish succeeds, second publish with N receives conflict and cannot overwrite.
- Two concurrent edits attempting overlapping shifts for the same staff member cannot both publish.
- Cross-midnight shift is accepted when its end instant is later; reversed/zero-length interval is rejected.
- Venue A manager cannot read, edit, publish, or infer staff/roster data for venue B.
- Non-manager cannot publish; client-supplied venue ID cannot change the server-derived venue.
- Retrying an identical idempotency key/payload returns the original result without a second audit event; changed payload under same key is rejected.
- A failed validation leaves draft revision, published snapshot, and audit history unchanged.
- Published snapshots are immutable; later draft edits create a new revision and do not rewrite history.
- Scheduled status remains distinct from clocked-in status.

## Release boundary

This contract is not permission to expose an endpoint. Before any HTTP route is enabled, verify session authentication, CSRF/origin protection for cookie-authenticated writes, route-level RBAC, venue isolation, secret hygiene, error handling, migration safety, and the focused tests above. Keep the system local/offline and use synthetic staff until those gates are independently verified.
