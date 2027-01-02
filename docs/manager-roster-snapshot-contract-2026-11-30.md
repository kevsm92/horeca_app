# Manager weekly roster snapshot — Python API contract (2026-11-30)

Status: **proposed, not implemented**. Scope: one backend contract for issue #4; no claims of live staff presence.

## Read endpoint

`GET /api/v1/manager/roster?week_start=YYYY-MM-DD`. The requested date MUST be a Monday in the venue's configured IANA timezone (default only if explicitly configured). Authenticated manager-only access; venue ID is derived exclusively from the server-side authenticated session, never a query parameter or header. A forbidden request returns 403, an unauthenticated request 401, malformed week 422. `Cache-Control: private, no-store`.

Response example (all fictional):
```json
{
  "schema_version": 1,
  "venue_timezone": "Europe/Brussels",
  "week_start": "2026-11-30",
  "generated_at": "2026-11-30T08:00:00Z",
  "source": "synthetic",
  "revision": 3,
  "staff": [{"id": "staff-demo-1", "display_name": "Demo Alex", "role": "server"}],
  "shifts": [{"id": "shift-demo-1", "staff_id": "staff-demo-1", "station_id": "floor", "starts_at": "2026-11-30T09:00:00+01:00", "ends_at": "2026-11-30T17:00:00+01:00", "status": "draft"}],
  "attendance": {"availability": "unavailable", "clocked_in_staff_ids": null}
}
```

`attendance.availability` is `available` only with verified kiosk punch events, and never inferred from shifts. `null` means unknown/unavailable, not zero. `generated_at` denotes snapshot generation, not the last time a worker was seen. No mobile punch endpoints. Shift boundaries must include explicit UTC offsets and be compared as instants, including cross-midnight and DST transitions.

## Server-side requirements

Use venue-scoped SQLite tables and foreign keys for staff, stations, shifts, revisions and audit events. Query by session-derived venue; reject cross-venue staff/station IDs. Order shifts by start instant then stable ID. Never return HR absence reasons, wages, private contacts or diagnosis. Require a stable revision for future optimistic writes; publishing is a separate manager-authorized command with audit provenance and conflict detection, not part of this read endpoint.

## Minimal acceptance tests for implementation

1. Unauthenticated 401; staff/nonmanager 403; manager of venue B cannot read venue A.
2. Monday validation; explicit timezone; cross-midnight and DST-offset shift fixture.
3. Scheduled shifts do not imply clocked-in staff; missing punch source yields null, not zero.
4. Stable ordering, snapshot revision and generated timestamp; no private HR fields.
5. SQLite failure returns sanitized 5xx without leaking SQL, secrets or other tenants.

## Follow-up

Inspect verified Python API and migrations on `develop` before implementing; avoid introducing a competing framework. Add focused contract tests and authenticated React consumption only after the endpoint and tenant/RBAC gates are verified. This document does not authorize deployment or processing actual staff data.
