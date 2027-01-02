# Weekly roster read contract (Python API)

Status: design contract only; no runtime behavior is claimed by this document.

This contract is the next backend slice for issue #4. It deliberately keeps the
React roster read-only until the Python service, authentication, venue scoping,
and manager authorization are verified. All examples and identifiers are
synthetic.

## Endpoint

`GET /api/v1/venues/{venue_id}/roster?week_start=YYYY-MM-DD`

- The authenticated principal and active venue membership are resolved by the
  server-side session. A path venue identifier is a selector, never authority.
- Require the venue-scoped `roster:read` permission (manager role or an
  explicitly granted equivalent). Return 401 for no valid session and 403 for
  missing membership/permission; do not reveal whether another venue exists.
- `week_start` must be a valid ISO date that is a Monday in the venue's
  configured IANA timezone. Reject invalid dates with 400.
- Return only staff records and shifts belonging to the authorized venue.
  Never include private HR/absence details, wage data, diagnoses, or
  authentication identifiers in this manager roster response.

## Response envelope

```json
{
  "schema_version": "1",
  "venue_timezone": "Europe/Brussels",
  "week_start": "2026-12-21",
  "revision": 17,
  "generated_at": "2026-12-26T16:00:00+01:00",
  "data_status": "available",
  "staff": [
    {
      "staff_id": "staff_demo_001",
      "display_name": "Sofia Demo",
      "role_label": "Floor lead",
      "station_label": "Floor",
      "shifts": [
        {
          "shift_id": "shift_demo_001",
          "starts_at": "2026-12-21T11:00:00+01:00",
          "ends_at": "2026-12-21T19:00:00+01:00",
          "status": "scheduled"
        }
      ]
    }
  ]
}
```

All timestamps must be timezone-aware ISO-8601 values. Preserve the actual
offset across daylight-saving transitions. A shift ending after midnight has
an end date on the following local calendar day; do not encode it as an
ambiguous time-only string.

## Explicit states

- `available`: authoritative roster data was read successfully.
- `empty`: the authorized venue has no shifts/staff in the requested week.
- `unavailable`: source data is not configured or could not be obtained.
  Include a stable machine-readable reason without leaking internals.

The endpoint must not synthesize staff or shifts. The existing browser demo
fixture remains explicitly fictional and is not an API fallback. Do not map
unknown or unavailable data to an empty roster or to "Off".

## Attendance boundary

This response describes planned shifts only. It MUST NOT infer attendance
from a scheduled shift. Actual presence is a separate kiosk-only attendance
domain and may be exposed only through a separately authorized, verified
read contract. No mobile punch flow is introduced here.

## Consistency and query behavior

- Read the roster and its revision from one consistent database snapshot.
- Sort staff by stable display order then stable ID; sort shifts by start instant
  then ID. Return all shifts overlapping the requested local Monday–Sunday
  interval, including cross-midnight shifts that begin before or end after it.
- A revision is monotonically increasing per venue and changes on every
  committed roster mutation. It is an opaque concurrency token, not a
  timestamp.
- Paginate only if a documented maximum is exceeded; pagination must retain
  the same snapshot/revision across pages or return a conflict requiring retry.

## Minimum implementation gates

1. Derive venue scope from the authenticated membership, then verify any
   requested venue selector against it.
2. Enforce manager read permission server-side; never trust a React route guard.
3. Parameterize all SQL and include venue predicates in every staff/shift join.
4. Use a single read transaction for revision, staff, and shifts.
5. Return generic 404/403 behavior that cannot be used to enumerate tenants.
6. Add tests for unauthenticated access, non-manager access, cross-venue IDs,
   empty vs unavailable, stable revision, timezone offsets, DST, and
   cross-midnight overlap.
7. Keep this endpoint read-only. Roster create/edit/publish requires a separate
   mutation contract with expected-revision checks, overlap validation, audit
   records, and explicit manager authorization.

## Deferred

This contract does not implement live attendance, KPI aggregates, roster
mutation/publishing, notifications, or employee self-service. Those remain
separate increments after the Python HTTP application and storage paths are
verified. No external communications, payroll actions, or production data
are permitted in the prototype.
