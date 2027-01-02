# Operational KPI provenance and unavailable-state contract

2026-11-30 Europe/Brussels · Issue #4 · **Architecture-only; no live endpoint or test execution claimed**.

## Scope of this increment

Define a narrow, read-only manager dashboard KPI response that cannot misrepresent fictional, stale or absent operational data as live restaurant figures. Proposed route `GET /api/v1/manager/operations/summary?window=day`. Implement only after inspecting the actual Python HTTP application, authentication middleware and SQLite schema on `develop`; do not create a parallel API stack.

## Security and source boundaries

Authenticate the server session; derive venue ID exclusively from server-side membership and require manager/operations-read authorization. No client venue selector may override this. All aggregate queries must filter `venue_id` and use one consistent database snapshot. Never expose individual staff punch events or employee scores in this dashboard. Do not query external payment providers, send notifications, or access production data.

## Response shape

```json
{
  "schema_version": 1,
  "venue_timezone": "Europe/Brussels",
  "window_start": "2026-11-30T00:00:00+01:00",
  "window_end_exclusive": "2026-12-01T00:00:00+01:00",
  "generated_at": "2026-11-30T20:00:00Z",
  "data_classification": "synthetic",
  "metrics": {
    "orders_created": {"status": "unavailable", "value": null, "unit": "count", "source": null, "as_of": null},
    "kitchen_open_tickets": {"status": "unavailable", "value": null, "unit": "count", "source": null, "as_of": null},
    "tables_occupied": {"status": "unavailable", "value": null, "unit": "count", "source": null, "as_of": null},
    "reservations_due": {"status": "unavailable", "value": null, "unit": "count", "source": null, "as_of": null},
    "sales_cents": {"status": "unavailable", "value": null, "unit": "EUR_cent", "source": null, "as_of": null}
  }
}
```

All example timestamps are invented contract fixtures, not readings. Each metric status is one of `available`, `unavailable`, `stale`, `error`. Only `available` may contain a numeric value; **zero** means a verified empty aggregation, never missing instrumentation. `source` names a verified local domain table/event family, and `as_of` is the latest committed source-event timestamp, not response generation time. If no trustworthy event timestamp exists, return `unavailable`. Currency remains integer EUR cents. Synthetic values must always be visibly labeled synthetic in consumers.

## Time semantics and accuracy

Compute the day boundary in the venue's configured IANA timezone and convert to UTC for half-open queries. DST days may have 23 or 25 hours. Define each metric before implementation: orders_created counts accepted orders once by stable order ID; kitchen_open_tickets counts nonterminal tickets; tables_occupied counts active verified seating sessions (not reservations); reservations_due counts active expected arrivals within the window; sales_cents sums finalized mock receipts only, never unpaid carts or authorizations. If source semantics cannot be verified in code, keep the corresponding metric unavailable.

## Focused acceptance checks for future implementation

1. No session -> 401; authenticated nonmanager -> 403.
2. Venue A manager cannot observe Venue B aggregates, even with a forged venue query/header.
3. No domain table/source -> unavailable with null value, not 0.
4. Existing verified empty source -> available with 0; delayed source -> stale with null value.
5. Boundary fixtures on a Brussels DST day group events by local calendar day correctly.
6. Repeated orders/events are not double counted; monetary totals remain integer cents.
7. No network calls, real staff/guest records, activated payments, or deployment.

## Dependencies and next slice

First inspect remote `develop` Python app/schema, issue #4 and earlier completed runs; implement a single verified metric with minimal auth/tenant tests, then extend source by source. Coordinate UI with the separate React sprint. No change to `main`, no public backend and no spending. This specification is a distinct contract increment, not a deployed dashboard.
