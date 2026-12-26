# Weekly roster publication: Python backend contract (2026-11-30)

Status: **architecture-only; not implemented or security-verified**. Scope: one narrowly bounded issue #4 prerequisite, manager publication of a venue-specific weekly roster snapshot. This document does not assert that a backend, migrations or tests already exist in `develop`.

## Boundary and invariants

- A week is identified by its **Monday calendar date in Europe/Brussels**, not by a fixed 168-hour UTC interval. Persist shift start/end as UTC instants and record the venue IANA timezone; render local dates with `zoneinfo` to survive DST transitions.
- Authenticate the server session, derive `venue_id` and actor from the authenticated server-side principal, and require a venue-scoped `roster:publish` manager grant. Never trust a request-provided venue or role.
- A draft has `revision INTEGER NOT NULL`, a unique `(venue_id, week_start)`, and ordered shifts with stable IDs. A publication creates an immutable snapshot with `publication_number`, `source_revision`, `published_at_utc`, and `published_by_actor_id`. Later draft edits do not mutate published snapshots.
- Require `expected_revision` on publication. Within a single SQLite `BEGIN IMMEDIATE` transaction, check draft revision, validate all shift references belong to the same venue, reject overlaps for each employee and any nonpositive shift duration, insert the snapshot and its shift rows, then commit. Stale revision -> HTTP 409, no snapshot. Unique `(venue_id, week_start, source_revision)` prevents duplicate publication. If the same revision is already published, return its existing snapshot (idempotent retry) only after authentication and authorization.
- Published means **scheduled**, not present. Actual attendance must come from separate approved kiosk clock events; never derive presence or disciplinary status from the roster.
- No employee health, diagnoses, salary, or private contact details in manager roster payloads. Fictional worker IDs only until privacy and RBAC are validated.

## Proposed Python HTTP interface (not live)

`POST /api/v1/manager/rosters/{week_start}/publish`

JSON request: `{"expected_revision": 7}`; session cookie plus verified same-origin CSRF token for a state-changing browser request. No client-supplied venue or actor ID. Success 200 returns `{"week_start":"2026-11-30","source_revision":7,"publication_number":2,"published_at_utc":"<server-generated ISO8601>","shifts":[...]}`. The example revision and publication number are illustrative, not live data.

Errors: 401 unauthenticated; 403 unauthorized; 400 invalid Monday/date or malformed revision; 404 draft absent **within authorized venue**; 409 stale revision/overlap; 503 transient storage failure (no partial publication). No cross-venue existence disclosure.

## Minimal acceptance tests required before implementation is accepted

1. Manager in venue A can publish only A's draft; manager B cannot publish A's roster even if an identifier is guessed.
2. Non-manager and unauthenticated callers are rejected; forged/missing CSRF rejected.
3. Two writers racing with the same expected revision produce one immutable snapshot; the other receives the existing idempotent result or 409 as appropriate, never a duplicate.
4. A changed draft revision yields 409 and no publication; an already published snapshot remains byte-for-byte unchanged after later draft edits.
5. Overlapping employee shifts, foreign-venue station/employee references, invalid local week and DST-edge shifts fail safely.
6. Scheduled employees with no kiosk punch remain `scheduled`, never `present`; no private HR fields leak.
7. Transaction rollback under injected insert failure leaves no partial snapshot or rows.

## Dependencies / follow-up

Inspect the actual Python HTTP framework, authentication/session/CSRF mechanisms, SQLite schema, staff/shift model, existing tests and issue #4 work before implementing this endpoint. Add migration, Python route/service and focused SQLite concurrency/tenant tests only against verified code. Do not edit the separately scheduled React UI. No external communications, payments, production data or deployment; €0 additional spending.
