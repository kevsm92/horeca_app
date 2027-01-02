# Manager weekly roster read contract v1 (synthetic-only)

Status: **architecture specification, not implemented**. 2026-12-01 Europe/Brussels. Workstream: issue #4, manager dashboard and weekly roster. This increment defines only the **authorized weekly roster read** contract. No real staff records, live KPI claims, deployment or write routes.

## Verified baseline and boundary

The reachable `develop` README describes an initialized repository without recovered historical sprint archives. No Python HTTP application or roster module was verified in this run. Do not assume earlier hourly work was merged. Integrate this contract only after inspecting a real backend, schema and authentication layer; never expose an unauthenticated endpoint.

## Endpoint and request

`GET /api/v1/manager/roster/weeks/{week_start}`, where `week_start` is a valid ISO Monday (`YYYY-MM-DD`), interpreted in the venue's IANA timezone (e.g. `Europe/Brussels`). The venue ID MUST be derived from an authenticated server-side principal, not a query/header/body parameter. The authenticated principal MUST hold a venue-scoped `roster:read` manager grant. A manager with grants for multiple venues must use an existing authenticated venue-selection mechanism, validated against their grants; never trust an arbitrary venue ID. Request is read-only and must not change shift state.

Successful JSON (`200`) uses a single consistent DB snapshot:

```json
{
  "schema_version": 1,
  "week_start": "2026-11-30",
  "week_end_exclusive": "2026-12-07",
  "timezone": "Europe/Brussels",
  "revision": 12,
  "generated_at": "2026-12-01T02:00:00Z",
  "source": "synthetic",
  "shifts": [
    {
      "shift_id": "shift-fictional-001",
      "staff_id": "staff-fictional-001",
      "display_name": "Example Worker",
      "station_id": "station-kitchen",
      "start_at": "2026-12-01T10:00:00+01:00",
      "end_at": "2026-12-01T16:00:00+01:00",
      "publication_state": "published"
    }
  ]
}
```

All names and IDs above are invented. The `revision` is monotonically incremented by venue/week roster mutations and is suitable for later optimistic concurrency checks; it is **not** a global sequence. Shift intervals are half-open [start,end), strictly positive, offset-aware, and may cross local midnight or daylight-saving changes. Query shifts overlapping the local week interval, not merely shifts whose start lies inside it; do not truncate stored shift timestamps. Sort by start instant, then shift ID. Return an empty `shifts` array for a legitimate empty roster, not synthetic placeholder shifts. The `source` field must reflect the actual dataset and must not say `live` merely because the HTTP request is recent.

## Failure and confidentiality contract

- `401` unauthenticated, `403` authenticated but no venue-specific `roster:read` permission, `422` malformed/non-Monday/invalid date; use generic errors without staff identifiers.
- `503` trusted storage unavailable, with no fabricated roster or cached values misrepresented as current. Set `Cache-Control: no-store` on all responses containing workforce information; do not put staff data in URL or server access logs.
- Only minimum necessary roster fields; exclude salaries, HR absence reasons, diagnoses, contact details, punches and inferred presence. **Scheduled is not clocked in.** A separate explicitly permissioned attendance feed must distinguish presence from schedule and must never infer presence from this endpoint.
- SQLite access: parameterized predicates for `venue_id` and overlap `shift_start < week_end_utc AND shift_end > week_start_utc`, plus foreign-key checks ensuring staff and station belong to the same venue. Authorize before querying. Use one read transaction for revision and shifts.

## Minimal integration acceptance tests (pending implementation)

1. Authenticated manager receives only their venue's shifts, correctly ordered; second venue's staff and station are absent even with colliding IDs.
2. Anonymous returns 401; staff without manager grant returns 403; manager of another venue cannot access the roster via a forged venue header.
3. Sunday/nonexistent date rejected; DST boundary and cross-midnight shifts appear exactly once when overlapping; empty week returns [] with a valid revision.
4. Snapshot revision matches the returned rows under concurrent publishing; no partial week result. Storage failure returns 503 and no fictional fallback.
5. Response contains no health/pay/contact/punch fields; scheduled shift does not imply actual presence; no-store header is present.

## Dependencies and next bounded increment

Recover/inspect the actual Python HTTP app, venue membership/RBAC and SQLite staff/shift tables; implement a venue-scoped read repository and these focused tests before wiring any React roster view. Subsequent independent increments: safe draft edits with expected revision, publish transition with conflicts, and authenticated operational KPIs with explicit unavailable metrics. No public backend deployment until the separately mandated auth, CSRF, tenant isolation, secrets and security tests are verified. No paid services, real data or external communications.
