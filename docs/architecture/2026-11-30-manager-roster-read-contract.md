# Manager weekly roster snapshot contract — 2026-11-30

Status: **architecture-only**, pending inspection of the actual Python HTTP and storage modules. Tracks [issue #4](https://github.com/kevsm92/horeca_app/issues/4). This document does not claim an endpoint exists.

## One bounded milestone: authenticated weekly read contract

Proposed `GET /api/v1/manager/roster?week_start=YYYY-MM-DD` (Monday, Europe/Brussels). Only manager-authorized users may read a roster for their **server-derived** venue; reject a client-supplied venue override. Return 401 for no session, 403 for insufficient role, 400 for invalid/non-Monday dates. No staff health, wages, or private contact fields.

Response example (entirely fictional; **not live**):

```json
{
  "schema_version": 1,
  "source": "synthetic",
  "venue_timezone": "Europe/Brussels",
  "week_start": "2026-11-30",
  "revision": 3,
  "published": false,
  "generated_at": "2026-11-30T03:00:00Z",
  "shifts": [
    {
      "id": "shift-fictional-001",
      "staff_id": "staff-fictional-001",
      "display_name": "Alex Example",
      "station": "bar",
      "starts_at": "2026-11-30T17:00:00+01:00",
      "ends_at": "2026-12-01T01:00:00+01:00",
      "status": "scheduled"
    }
  ],
  "attendance": {"status": "unavailable", "reason": "kiosk_punch_source_not_integrated"}
}
```

## Invariants and implementation gates

- Read the actual Python framework, authentication middleware, SQLite schema and prior roster code before adding the route; do not create a second HTTP service or database.
- Query only rows belonging to the authenticated venue; parameterize SQL. Use a single consistent read transaction for revision and shifts. Stable shift IDs, half-open UTC intervals and timezone-aware serialization; include shifts crossing either week boundary, clipping only in the UI.
- A scheduled shift **never** establishes physical presence. Attendance must come from verified kiosk punch events, or be explicitly unavailable; never synthesize actual clock-in.
- No fabricated operational statistics: missing sources are `unavailable`, not zero. No external notification, mobile punching or payroll side effect.
- Revisions are monotonic within venue/week; future writes require manager role, expected revision, overlap/conflict validation and audit provenance. This milestone does not authorize writes.
- Keep all data synthetic until RBAC, retention and privacy gates are verified. Do not deploy publicly.

## Minimum executable acceptance tests for a later implementation

1. Manager from venue A sees only A's shifts; a venue B shift with identical week is absent.
2. Unauthenticated and non-manager requests fail closed; forged venue query/header cannot widen scope.
3. Invalid date, Sunday week start and naive timestamp are rejected.
4. Overnight shift ending Tuesday is included in Monday week, and a shift crossing the next Monday boundary is included consistently.
5. A roster with no shifts returns `shifts: []` while absent kiosk integration returns `attendance.status: unavailable` rather than `present: 0`.
6. Read snapshot revision and shift set are transactionally consistent under concurrent edits.

## Blockers / next dependency

GitHub connector confirms the repository and `develop` exist, but repository directory enumeration and local clone are unavailable in this run. Known candidate backend paths returned 404; the actual Python code and previous sprint test inventory were **not recovered**. Next run: locate verified backend files and existing roster endpoints, then implement the smallest missing authenticated read slice with focused tests. Do not interpret this contract as tested implementation.
