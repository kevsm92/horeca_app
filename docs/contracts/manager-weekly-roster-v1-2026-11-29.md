# Manager weekly roster API — v1 contract (2026-11-29)

Status: **architecture contract only; NOT an implemented endpoint**. Issue #4. Target branch: develop. This increment defines the backend/frontend boundary without modifying the separate React UI sprint.

## Endpoint

`GET /api/v1/manager/roster?week_start=YYYY-MM-DD`

- Require an authenticated, revocable server-side session. Derive `venue_id` and authorized manager role from the server session; never accept tenant identity from query, header, or JSON body. Deny cross-venue staff access.
- `week_start` must be an ISO Monday date in the venue's configured IANA timezone; reject malformed/non-Monday dates with 422. Do not silently shift weeks. Rate-limit as appropriate.
- Return `Cache-Control: private, no-store`; use structured errors: 401 unauthenticated, 403 insufficient manager permission, 422 invalid week, 503 unavailable storage. Never turn unavailable data into zero counts.
- Success payload shape:

```json
{
  "schema_version": 1,
  "week_start": "2026-11-23",
  "timezone": "Europe/Brussels",
  "source": "synthetic",
  "generated_at": "2026-11-29T03:00:00Z",
  "revision": 4,
  "publication_status": "draft",
  "staff": [
    {"id":"staff-fictional-1","display_name":"Alex Example","role":"server","station":"dining"}
  ],
  "shifts": [
    {"id":"shift-fictional-1","staff_id":"staff-fictional-1","starts_at":"2026-11-27T17:00:00+01:00","ends_at":"2026-11-28T01:00:00+01:00","status":"scheduled"}
  ]
}
```

`source` is `synthetic` for demo data and `verified_storage` only when the authenticated persistent backend actually supplies records. No claim of live presence is permitted from scheduled shifts. `generated_at` is the response creation instant, not the last attendance event. Keep attendance separate and kiosk-only.

## Persistence and conflict invariants

Store `venue_id` on staff, station, shift, and roster-week rows. Foreign keys must include venue membership (composite FK or explicit transactional check). Unique roster identity: (`venue_id`, `week_start`). Shift times are timezone-aware instants; enforce end > start and reasonable configurable duration, including overnight shifts and DST transitions. Reject overlapping active shifts for the same employee in a venue; transactional validation is mandatory. For writes, require manager permission, expected roster revision and an atomic compare-and-swap; stale revision returns 409 with no partial changes. Publishing records actor, revision, and timestamp in append-only audit events; no notifications or mobile punches.

## Focused acceptance tests before implementation is considered complete

1. Anonymous -> 401; staff role -> 403; authorized manager -> 200.
2. Manager A cannot retrieve staff or shifts from venue B, even by forged venue query/header.
3. Invalid/non-Monday week -> 422; cross-midnight shift remains one shift with explicit offset.
4. Empty roster -> valid empty arrays, not invented shifts; database failure -> 503, not empty arrays.
5. Two concurrent edits with identical expected revision -> exactly one success, one 409; overlapping shifts -> rejection and rollback.
6. Snapshot must not infer `clocked_in` from a scheduled shift; actual presence requires separate verified kiosk punch events.
7. All fixtures fictional; no payroll, medical absence, real communications, payment or public deployment.

## Implementation dependencies and next increment

Locate and verify current Python HTTP application, authentication/session middleware, SQLite migrations, and roster schema on remote develop. If absent, implement the smallest authenticated Python read adapter and focused tests before wiring React. React's manager dashboard/weekly roster remains owned by the separate frontend sprint. This document does not certify security, implementation, or successful test execution.
