# Manager operational KPI contract — v1

Status: design contract only; no live KPI endpoint is claimed by this document.
Scope: the manager dashboard work tracked by issue #4. This increment defines the response semantics for operational counts before wiring any source data.

## Security boundary

- Authenticate the request before resolving venue context.
- Derive the venue exclusively from the authenticated server-side session/membership; ignore any client-supplied venue identifier.
- Require the manager/owner permission for dashboard aggregates. Apply venue scope inside every source query, not after aggregation.
- Return no staff health, payroll, customer identity, or unnecessary line-level data.
- Do not expose this contract publicly until session security, CSRF/origin controls, authorization and tenant-isolation tests are verified.

## Request

`GET /api/v1/manager/operations?from=<RFC3339>&to=<RFC3339>&timezone=<IANA>`

The server validates a bounded interval (maximum 31 days), parses RFC3339 instants, and validates the IANA timezone. The timezone affects calendar bucketing only; stored event instants remain timezone-aware UTC instants. The venue timezone should be authoritative when configured; a client timezone must not redefine venue policy.

## Response envelope

```json
{
  "schema_version": 1,
  "generated_at": "2026-12-12T05:00:00Z",
  "venue_timezone": "Europe/Brussels",
  "range": {
    "from": "2026-12-11T23:00:00Z",
    "to": "2026-12-12T23:00:00Z"
  },
  "metrics": {
    "scheduled_shifts": {
      "status": "available",
      "value": 4,
      "unit": "shifts",
      "as_of": "2026-12-12T04:59:30Z",
      "source": "published_roster"
    },
    "clocked_in_staff": {
      "status": "unavailable",
      "value": null,
      "unit": "people",
      "as_of": null,
      "source": null,
      "reason": "attendance_source_not_integrated"
    },
    "accepted_orders": {
      "status": "empty",
      "value": 0,
      "unit": "orders",
      "as_of": "2026-12-12T04:58:00Z",
      "source": "verified_order_events"
    }
  }
}
```

The example is illustrative, not production data. Never seed or return those example values as live figures.

## Metric state semantics

- `available`: source is verified and a value is known (including a genuine zero).
- `empty`: source is verified and queried successfully, with no qualifying records; value is zero.
- `unavailable`: no trustworthy source/integration exists; value, timestamp and source are null.
- `stale`: source exists but freshness exceeds the metric-specific configured threshold; return the last known value and timestamp only if policy permits, and identify it as stale.
- `forbidden`: authorization failed; return HTTP 403 rather than a metric payload.
- `error`: source failed; do not convert the failure to zero.

Every metric carries its own source and `as_of` timestamp. The envelope's `generated_at` is not a substitute for source freshness. Order value is not captured revenue; revenue must remain a separate metric backed by a verified settlement/reconciliation source. No inferred attendance from scheduled shifts.

## Initial metric definitions

| Metric | Authoritative source | Rule |
|---|---|---|
| Scheduled shifts | Published roster revision | Count shifts overlapping the requested interval; distinguish draft from published. |
| Clocked-in staff | Trusted kiosk punch/session events | Count distinct active staff with an unmatched valid clock-in; schedule alone never establishes presence. |
| Accepted orders | Accepted order events | Count accepted, non-cancelled orders in the interval; exclude test fixtures from live mode. |
| Open kitchen tickets | KDS ticket state | Count tickets in explicitly open states; identify source freshness. |
| Occupied tables | Active seating sessions | Count tables with a current active session; do not infer from reservations. |
| Reservations | Confirmed reservation records | Count confirmed bookings by start instant; cancelled/no-show states are separate. |
| Sales / captured revenue | Verified sale and settlement ledgers respectively | Keep order value, gross sales, refunds and captured/settled revenue distinct. If a ledger is absent, report unavailable. |

## Aggregation and integrity

- Use half-open time ranges `[from, to)` to avoid boundary double counting.
- Convert event instants to the venue timezone only for date grouping and display; handle DST transitions with timezone-aware libraries.
- Apply venue predicates before grouping, joining or counting. Do not aggregate cross-venue and filter afterward.
- Deduplicate by stable event/transaction identifiers. Exclude cancelled orders and voided lines; model refunds/reversals explicitly rather than silently subtracting or counting them as new sales.
- Do not combine data from browser demo state with backend aggregates.
- Return deterministic series buckets with explicit bucket start/end instants and status per bucket; missing buckets are not automatically zero.
- Bound range, bucket count and query cost. No external cache or paid infrastructure is required for v1.

## Required focused tests before endpoint exposure

1. Unauthenticated request rejected; authenticated non-manager forbidden.
2. Venue A cannot observe Venue B records, including via joins and aggregate counts.
3. Scheduled shifts never increment clocked-in staff.
4. Genuine zero returns `empty`; missing source returns `unavailable`; source exception returns `error`, never zero.
5. Half-open boundary, DST spring-forward/fall-back and cross-midnight shifts are handled consistently.
6. Cancelled orders, voided lines, duplicate events and refunds follow the definitions above.
7. Invalid timezone, malformed interval and interval over 31 days are rejected.
8. All timestamps are timezone-aware and source freshness is independent of generation time.

## Current implementation gate

This repository inspection did not establish a verified authenticated Python HTTP endpoint or authoritative operational event ledgers. Therefore this contract must not be presented as an implemented API, and no live KPI values should be displayed. Next implementation dependency: inspect the current `develop` backend tree and add the smallest authenticated, venue-scoped read adapter only after the actual framework, session model and source tables are verified.
