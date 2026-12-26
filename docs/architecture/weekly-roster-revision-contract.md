# Weekly roster revision and publication contract

Status: design contract; not an implemented API.
Date: 2026-12-10
Scope: one bounded workforce-foundation increment for manager-authored weekly rosters.

## Trust boundary

- Resolve the acting user, venue, and manager permission from the authenticated server-side session.
- Never accept a venue identifier from the request as an authorization decision. If a venue selector is supported, verify membership and permission server-side before resolving it.
- Keep all staff, stations, shifts, revisions, and audit records venue-scoped. Staff identities and examples remain fictional until security and privacy approval.
- This contract does not enable public HTTP access, mobile punches, payroll, or employee surveillance.

## Aggregate and revision model

A roster is identified by `(venue_id, week_start_date)`, where the date is the venue-local Monday in ISO-8601 calendar form. Store the venue IANA timezone separately; do not infer it from the server clock.

Each saved roster has:
- monotonically increasing integer `revision`, starting at 1;
- `status`: `draft` or `published`;
- `updated_at` as a UTC instant;
- `updated_by` as the authenticated actor ID;
- shift rows with stable IDs, staff ID, station ID, local start/end values, and explicit timezone/offset resolution.

A shift crossing midnight is represented by distinct start and end instants. Reject non-positive durations and ambiguous/nonexistent local times unless the caller supplies a valid explicit offset and the venue's timezone rules resolve it unambiguously.

## Read and write semantics

1. A manager read returns the roster revision and status with the authorized venue's shifts only.
2. A create/edit request must include `expected_revision` (0 means no roster exists). The server validates every referenced staff member and station belongs to the resolved venue and is active.
3. Apply the complete validated change in one database transaction. Compare the stored revision under the same transaction; if it differs, return a conflict and do not write any partial changes.
4. On success, increment revision exactly once and append an audit event recording actor, venue, roster key, old/new revision, operation type, and server timestamp. Audit entries are append-only.
5. Publishing is a separate manager-authorized transition with its own `expected_revision`; it increments revision and records who published it. Editing a published roster requires an explicit new draft/revision workflow, not silent mutation.
6. Reject overlapping shifts for the same staff member within the venue unless a future, explicit policy permits them. Do not silently move or delete existing shifts to make a request pass.

## Suggested versioned HTTP shape (not yet implemented)

- `GET /api/v1/rosters/{week_start}`
- `PUT /api/v1/rosters/{week_start}` with `expected_revision` and validated shift set
- `POST /api/v1/rosters/{week_start}/publish` with `expected_revision`

Responses should include `revision`, `status`, and canonical UTC instants plus venue-local display metadata. Return 409 for stale revisions, 403 for insufficient permission, 404 for resources outside the resolved venue (avoid cross-tenant existence leaks), and 422 for invalid schedule data. Do not echo secrets or internal database details.

## Minimum focused tests before implementation is exposed

- Two concurrent writes with the same expected revision: exactly one succeeds; the other receives 409; no lost update.
- A stale publish request cannot publish a newer revision.
- Cross-venue staff/station IDs are rejected without revealing their existence.
- Non-manager actors cannot read manager roster data or write/publish.
- Invalid, overlapping, DST-ambiguous, and non-positive shifts are rejected.
- Audit event and roster revision commit atomically; rollback leaves neither partial shift changes nor a false audit record.
- A scheduled shift never implies clocked-in presence. Attendance remains sourced only from explicit authorized kiosk punch events.

## Dependencies and non-goals

Implementation requires a verified Python persistence/domain module, authenticated session middleware, server-derived venue context, role authorization, and transaction support. The currently reachable repository snapshot does not expose those source files, so this document deliberately specifies no runnable endpoint or claim of completed tests. React styling remains owned by the separate frontend workstream. No notifications, payroll exports, external integrations, or real staff data are included.
