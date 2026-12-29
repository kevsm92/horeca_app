# Manager operational statistics — Python-to-React contract (v1 draft)

Status: **contract specification only**. The current Python `horeca_ops` aggregate is an offline domain function; this document does not claim that an authenticated HTTP route or live operational adapters exist. Do not expose this contract publicly until the authentication, venue-resolution, authorization, CSRF/origin, and secret-hygiene gates are independently implemented and tested.

## Purpose

Define the smallest stable response boundary for issue #4. The Python application remains the source of truth. React consumes a versioned JSON response; it does not calculate operational facts from browser fixtures. No Node server or second database is introduced.

## Request

`GET /api/v1/venues/{venue_id}/operational-stats?from={RFC3339}&to={RFC3339}&bucket={hour|day}`

The path venue identifier is a requested resource selector only. The server must resolve the authenticated principal's permitted venue scope and reject cross-venue access; it must never trust the path value as authorization. The route is manager/owner-only and read-only. Validate the range, timezone offsets, and bucket; impose a bounded maximum range and response size.

## Response envelope

```json
{
  "schema_version": "1",
  "venue_id": "venue-demo",
  "generated_at": "2026-12-29T01:00:00+01:00",
  "venue_timezone": "Europe/Brussels",
  "metrics": {
    "actual_clocked_in_staff": {
      "value": 2,
      "status": "mock",
      "source": "synthetic",
      "as_of": "2026-12-29T00:55:00+01:00"
    },
    "scheduled_staff": {
      "value": 4,
      "status": "mock",
      "source": "synthetic",
      "as_of": "2026-12-29T00:55:00+01:00"
    },
    "accepted_orders": {
      "value": null,
      "status": "unavailable",
      "source": null,
      "as_of": null
    },
    "captured_sales_cents": {
      "value": null,
      "status": "unavailable",
      "source": null,
      "as_of": null,
      "currency": "EUR"
    }
  },
  "series": []
}
```

This is an illustrative schema example, not a report of actual venue data. Values in cents are integers. Sales means captured/settled revenue only; order value must be a separate metric and must never be substituted for captured sales.

## Metric semantics

- `value`: non-negative integer or `null`. `null` means no verified source value; it is not zero.
- `status`: `available`, `mock`, `stale`, or `unavailable`. Synthetic fixtures must remain `mock`; age policy may mark them `stale`. Never label mock data as live.
- `source`: stable source identifier or `null`; do not expose credentials, connection strings, SQL, or internal exception text.
- `as_of`: timezone-aware source timestamp or `null`. `generated_at` is the response-generation instant, not the source-data timestamp.
- `actual_clocked_in_staff` counts valid, current clock-in events only. A scheduled shift never implies attendance.
- `scheduled_staff` and `upcoming_shifts` derive from published/authorized roster snapshots. Draft shifts are not silently included.
- `pending_requests`, `accepted_orders`, `open_kitchen_tickets`, and `occupied_tables` are unavailable until their respective authoritative domain sources are connected and validated.
- `captured_sales_cents` is unavailable until a verified settlement/reconciliation source exists. No payment processor is activated for this milestone.

## Time-series contract

Each `series` entry has `metric`, `bucket_start`, `bucket_end`, `value`, `status`, `source`, and `as_of`. Bucket boundaries are RFC3339 instants. Generate buckets in the venue timezone but compare/order instants unambiguously; daylight-saving transitions may produce 23- or 25-hour local days. Do not fill missing buckets with zero: emit `value: null` and `status: unavailable` unless the source proves a true zero. The chart must have an equivalent accessible tabular representation in the React client.

## Failure and freshness behavior

- `401`: no authenticated session.
- `403`: authenticated principal lacks manager capability or venue access.
- `404`: requested venue is not visible to the principal (avoid cross-tenant existence leaks).
- `422`: invalid range, bucket, or timezone-aware timestamp.
- `429`: bounded request rate exceeded.
- `503`: required source unavailable; return no fabricated figures.
- Client states are distinct: loading, forbidden, empty, unavailable, stale, mock, and error. Show source and last-refresh timestamps. A stale response is not silently rendered as current.
- Refresh must be explicit or conservative; cancel obsolete requests and pause polling while the page is hidden. Do not cache one venue's response for another principal.

## Minimum acceptance tests before route exposure

1. Unauthenticated request is rejected; no data is returned.
2. Manager can read only the server-resolved permitted venue; cross-venue path substitution is denied.
3. Non-manager authenticated role is denied.
4. Empty source and unavailable source remain distinct from true zero.
5. Scheduled shifts do not affect actual clocked-in staff.
6. Mock and stale provenance survive JSON serialization.
7. Captured revenue is integer EUR cents and is not inferred from order totals.
8. Naive/future timestamps, invalid ranges, and invalid buckets are rejected.
9. DST boundary buckets are ordered by instant and preserve correct local labels.
10. No external communications, payment actions, staff punches, or data mutation occur on this read route.

## Dependencies / explicit non-claims

The repository currently has a pure Python `horeca_ops` aggregation model with unavailable/mock/stale semantics and focused unit tests. This specification does not implement an HTTP handler, authenticated session, venue resolver, live source adapters, or a frontend client. Keep all source values synthetic until the security/privacy review is complete.