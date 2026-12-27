# Staff self-service: own schedule read contract

Status: contract-only increment; no route or authentication implementation is claimed.
Date: 2026-12-27
Target: `develop`

## Scope

Define the minimum read-only weekly schedule response for an authenticated staff member. This is a prerequisite for the approved `/staff` self-service workspace; it does not create login, roster editing, attendance punches, or a public endpoint.

The server resolves the staff identity and active venue membership from the authenticated principal. The request must not accept `worker_id`, `employee_id`, or `venue_id` as authority. A week selector may be supplied as an ISO date, but the server validates it and interprets it in the venue's configured IANA timezone.

## Proposed contract

`GET /api/v1/staff/me/shifts?week_start=YYYY-MM-DD`

Successful response:

```json
{
  "schema_version": "1",
  "venue_timezone": "Europe/Brussels",
  "week_start": "2026-12-28",
  "week_end_exclusive": "2027-01-04",
  "schedule_revision": 12,
  "generated_at": "2026-12-27T18:45:00Z",
  "shifts": [
    {
      "shift_id": "synthetic-shift-001",
      "starts_at": "2026-12-29T10:00:00Z",
      "ends_at": "2026-12-29T18:00:00Z",
      "station_label": "Dining room",
      "role_label": "Server",
      "status": "published"
    }
  ]
}
```

All identifiers and records above are fictional examples. Times are absolute UTC instants; clients render them in `venue_timezone`. Cross-midnight shifts remain one interval. The week is a half-open local-calendar interval, converted to instants using timezone-aware rules (including DST transitions). A schedule revision identifies the published snapshot, not an employee performance metric.

Only published shifts assigned to the principal's own active employment episode are returned. Draft, unpublished, other-worker, other-venue and HR-only fields are excluded. No shift is not evidence of absence or availability; return an empty array with the requested interval.

## Authorization and response behavior

- Require a valid authenticated staff principal and active employment episode.
- Derive venue and worker identity server-side; reject ambiguous membership rather than guessing.
- Apply venue, worker, employment-episode and published-state predicates in the database query itself, not only after loading records.
- Default deny. A manager's access to this endpoint does not broaden it to team data; manager roster reads use a separate capability and route.
- Return a generic unauthorized/not-found response that does not reveal whether a supplied foreign worker or venue exists. Prefer not to accept either identifier at all.
- Set `Cache-Control: no-store`; do not place staff schedule payloads in shared caches, analytics, URLs, or client persistent storage.
- Exclude pay rates, earnings, absence reasons, medical data, contact details, private manager notes, correction evidence and other employees' names.
- Use server-generated `generated_at` and explicit revision metadata. If the projection is stale or unavailable, return an explicit service error/state; never fabricate an empty week or current schedule.
- Audit privileged manager access separately. Ordinary self-read may use minimized security telemetry without duplicating personal schedule details into logs.

## Minimal acceptance tests before implementation

1. Staff A receives only their own published shifts for the server-derived venue.
2. Supplying extra `worker_id` or `venue_id` query/body values cannot change scope; reject unknown parameters or ignore them consistently.
3. Staff A cannot retrieve Staff B's shifts, including by guessing a shift ID.
4. A staff principal with no active venue membership, a suspended identity, or an expired grant is denied.
5. A manager without the separate roster-read capability receives no team roster through this endpoint.
6. Draft/unpublished shifts are omitted; an actually empty published week returns `shifts: []`.
7. A cross-midnight shift and Europe/Brussels DST boundary render from UTC instants without changing the underlying interval.
8. Response contains no HR-sensitive fields and carries `Cache-Control: no-store`.
9. A stale/unavailable schedule projection is distinguishable from a valid empty week.
10. Concurrent roster publication cannot produce a mixed revision in one response.

## Implementation gate and dependencies

Do not expose this route until the Python HTTP application, authenticated principal, server-derived venue context, active employment/role-grant checks, CSRF/origin defenses for browser sessions, and negative tenant-isolation tests are verified. The current inspected repository evidence establishes the architecture and earlier roster design contracts, but not a verified staff HTTP/auth runtime or executable backend test harness. Keep this contract offline and synthetic until those dependencies exist.

No mobile punching, real staff records, external notifications, payroll output, paid service, or deployment is enabled by this increment.
