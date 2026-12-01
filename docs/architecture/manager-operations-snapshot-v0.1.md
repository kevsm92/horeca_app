# Manager operational KPI snapshot — contract v0.1 (2026-12-01)

Status: **architecture only, not implemented**. This specification is a bounded dependency of [issue #4](https://github.com/kevsm92/horeca_app/issues/4). The inspected `develop` README states that historical application sources have not been recovered; no Python HTTP implementation or executable tests were verified in this run.

## Proposed read endpoint

`GET /api/v1/manager/operations/snapshot?window_start=<RFC3339>&window_end=<RFC3339>`

The backend MUST derive `venue_id` from the authenticated server-side session, not a query/header/body supplied by the caller. Require an active session and explicit venue-scoped `operations:read` manager grant; reject unauthenticated callers (401), unauthorized roles (403), and invalid/oversized windows (422). Never return other venues' aggregates. No public deployment until session, CSRF/origin policy, RBAC, isolation and secret-handling gates have passing integration tests.

Response contract (illustrative, fictional values only):

```json
{
  "schema_version": 1,
  "generated_at": "2026-12-01T09:00:00Z",
  "window": {"start": "2026-12-01T08:00:00Z", "end": "2026-12-01T09:00:00Z"},
  "timezone": "Europe/Brussels",
  "metrics": {
    "orders_placed": {"status": "unavailable", "value": null, "unit": "count", "reason": "source_not_integrated"},
    "kitchen_open_tickets": {"status": "unavailable", "value": null, "unit": "count", "reason": "source_not_integrated"},
    "tables_occupied": {"status": "unavailable", "value": null, "unit": "count", "reason": "source_not_integrated"},
    "reservations_expected": {"status": "unavailable", "value": null, "unit": "count", "reason": "source_not_integrated"},
    "gross_sales_cents": {"status": "unavailable", "value": null, "currency": "EUR", "unit": "cent", "reason": "source_not_integrated"}
  }
}
```

Each metric has status `available | unavailable | stale`. Only `available` may have a non-null numeric value, including a legitimate zero. `unavailable` and `stale` MUST NOT be rendered as zero. Each available metric additionally requires `source`, `source_max_event_at` (UTC), `definition_version` and `observed_through` (UTC); stale retains its last value only in a separately named `last_known_value` field, never `value`. All timestamps must be timezone-aware; window semantics are start-inclusive/end-exclusive. Frontend labels must distinguish simulated/seed records from actual operational telemetry.

## Provenance and accounting rules

- Orders: count distinct venue-owned order IDs whose durable placement event falls in the window, not draft carts or retries.
- Kitchen: open ticket state from the authoritative KDS projection at `generated_at`, with projection freshness disclosed.
- Tables: count distinct active physical table assignments; do not infer occupancy from reservations or planned seating.
- Reservations: count active, noncancelled bookings with scheduled start in the window, using the venue's timezone and explicit DST handling.
- Sales: sum immutable captured **mock** payment amounts in integer EUR cents minus linked simulated refunds according to a versioned definition; never label mock payments as real revenue.
- If any source lacks verified persistence, integration or tenant isolation, report `unavailable`; do not manufacture live values.

## Minimal implementation acceptance tests (pending source recovery)

1. 401 without session; 403 for staff role; manager in venue A cannot read venue B, including crafted venue parameters.
2. Missing source returns `unavailable` + null; a real computed zero returns `available` + 0.
3. Duplicate order event/idempotency replay does not increase order count.
4. UTC window boundaries and Brussels DST transition are handled consistently.
5. Refunds never double-subtract; negative or overflowing cents and unverified payment state are rejected.
6. Response omits guest names, worker attendance identities, HR/pay data and secrets.
7. Snapshot uses consistent transactional read or documents source watermark/skew; timestamps never claim greater freshness than source.

## Next dependency

Recover and verify Python source on `develop`, then implement a venue-scoped read-only snapshot service and focused tests before wiring React manager UI. Weekly roster and scheduled-versus-actually-clocked-in views remain independent work items. This document does not authorize network integrations, live payment services, staff monitoring or deployment. Budget: €0.
