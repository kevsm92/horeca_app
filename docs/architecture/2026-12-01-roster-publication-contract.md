# Weekly roster API: revision-safe publication contract (2026-12-01)

Status: **architecture only / not implemented**. This document is a single scoped increment for issue #4. The verified `develop` README does not establish a runnable Python backend; do not expose endpoints until an authenticated venue-scoped application is recovered or built. All examples use fictional data.

## Boundary

Manager-only, venue-scoped weekly roster **publication** (not shift creation, payroll, or kiosk clock-in). Publish only an existing draft week with an exact expected revision. This prevents a stale manager tab from overwriting a colleague's changes.

Proposed endpoint: `POST /api/v1/roster/weeks/{monday}/publish`, JSON `{"expected_revision": 7}`. Week is an ISO local Monday in the venue's configured IANA timezone; reject other dates. Venue identity is derived **only** from authenticated server session; do not accept venue ID from request. Require active `roster:publish` permission, same-venue staff/stations, CSRF/origin protection on browser mutation, and audit actor ID. Do not infer actual presence from scheduled shifts.

## Storage transaction

`roster_weeks(venue_id, week_start_local, revision, state, published_at_utc, published_by, PRIMARY KEY(venue_id, week_start_local))`

`roster_shifts(venue_id, week_start_local, shift_id, staff_id, station_id, starts_at_utc, ends_at_utc, PRIMARY KEY(venue_id, shift_id))`

`roster_publication_events(venue_id, week_start_local, published_revision, actor_id, occurred_at_utc, event_id, PRIMARY KEY(venue_id, event_id), UNIQUE(venue_id, week_start_local, published_revision))`

Within one SQLite `BEGIN IMMEDIATE` transaction: select scoped week; require state=draft and revision=expected_revision; validate every shift's staff/station ownership, start < end, non-overlap for each staff member (including neighboring weeks), and permitted scheduling window; update state=published, revision=revision+1, published timestamp and actor; insert append-only publication event; commit. On any failure roll back all writes. A second publish with stale revision returns `409 revision_conflict` and does not create another event. Reject absent week with `404` (do not leak cross-venue existence), unauthenticated with `401`, insufficient grant with `403`, malformed input with `422`. Return `{"week_start":"2026-11-30","state":"published","revision":8,"published_at":"<server UTC timestamp>"}`; no personal contact or compensation data.

Published roster edits require a separate explicit amendment workflow and revision, never in-place silent mutation. Publication is internal only; no messages to staff or external calendar providers.

## Minimal acceptance tests (to implement against recovered Python API)

1. Authorized fictional venue A manager publishes revision 7 exactly once; event revision 8 is recorded in the same transaction.
2. Stale revision 7 after publication gives 409, unchanged shift rows, and exactly one event.
3. Venue B session cannot publish A's week even if it guesses the date; no cross-tenant information leaks.
4. Staff role without publish grant gets 403; missing session gets 401; missing/invalid CSRF gets rejected.
5. Overlapping staff shifts, invalid station/venue ownership, and invalid local Monday fail without partial writes.
6. Two concurrent managers publishing revision 7 produce one success and one conflict, with one audit event.
7. Clock-in/presence fields remain absent from roster publication and dashboard must show scheduled vs observed separately.

## Dependency and handoff

First verify repository tree, current Python HTTP/auth/SQLite modules, migration convention, and frontend issue #4 contract. Then implement the transaction and focused SQLite/API tests before any public deployment. No real employee data, external notifications, payment services, subscriptions, or paid hosting. €0 additional cost. This spec is **not** a claim of tests passing or code being operational.
