# Dashboard sales widgets: configuration contract (2026-12-08)

Status: design contract only; no implementation or live sales source is verified in the current `develop` checkout.

## Scope of this increment

Define the smallest backend-owned preference contract for the two optional manager widgets requested in issue #5:

- `recently_sold`: at most three latest completed sale lines.
- `top_sellers`: at most ten products ranked by units sold.

This increment deliberately does not implement a sales feed, aggregation, cache, HTTP route, or React UI. The repository's verified `develop` README describes framework-neutral operational KPI work but no public HTTP endpoint. Guessed backend paths were not found, so inventing an integration point would be unsafe.

## Preference record

Persist one record per venue and widget:

| Field | Type | Rule |
|---|---|---|
| `venue_id` | internal identifier | Derived from authenticated server context; never accepted as an authorization selector from the request body |
| `widget_key` | enum | `recently_sold` or `top_sellers` |
| `enabled` | boolean | Explicit opt-in; default false when no preference exists |
| `updated_at` | UTC timestamp | Assigned by the server |
| `updated_by` | internal principal ID | Authenticated manager/owner actor |

Uniqueness: `(venue_id, widget_key)`. Preference writes must be transactional and use the application's existing concurrency/versioning convention once that convention is inspected. Do not introduce a new database or cache dependency.

## Authorization and response rules

- Reads and writes require an authenticated principal with manager/owner permission for the server-resolved venue.
- Cross-venue reads/writes must fail closed; a caller-supplied venue identifier must not override session scope.
- A disabled widget is omitted from the widget payload, not returned as an empty result.
- An enabled widget with no qualifying sales returns an explicit empty state.
- An unavailable or stale source is represented as unavailable/stale, never as numeric zero.
- Only completed, non-cancelled sales qualify. Voided lines are excluded. Refunds/reversals must be represented by the authoritative sales model before counts or net revenue are exposed; do not infer refund semantics.
- Analytics payloads reference stable menu item IDs and safe image metadata only. They do not embed image bytes or expose customer/payment credentials.
- No values may be labelled “live” unless backed by a verified source and a trustworthy source timestamp.

## Proposed versioned response shape

```json
{
  "schema_version": 1,
  "source_status": "available",
  "as_of": "2026-12-08T12:00:00Z",
  "widgets": {
    "recently_sold": {
      "status": "available",
      "items": [
        {
          "sale_line_id": "synthetic-line-001",
          "menu_item_id": "synthetic-menu-001",
          "name": "Example dish",
          "quantity": 2,
          "sold_at": "2026-12-08T11:55:00Z",
          "unit_price_cents": 1450,
          "currency": "EUR",
          "image": null
        }
      ]
    },
    "top_sellers": {
      "status": "empty",
      "items": []
    }
  }
}
```

The example is illustrative synthetic data, not an actual sale. An API response must include only enabled widgets. A missing source must use `source_status: "unavailable"` and must not fabricate either widget's items.

## Filter contract

Shared period values: `today`, `yesterday`, `last_7_days`, `last_30_days`, or a validated custom half-open interval `[from, to)`. Resolve calendar boundaries using the venue's configured timezone; serialize instants as UTC. Category filtering is optional and may only be accepted when the verified menu catalog supports category identifiers. Reject inverted, excessively wide, or malformed custom intervals.

## Required focused tests before implementation is considered complete

1. Missing preference defaults disabled for each widget.
2. Enabling one widget does not enable the other.
3. Disabled widgets are omitted, not represented as empty.
4. Unauthorized principal cannot read or change preferences.
5. Venue A cannot read or change venue B preferences, including by tampering with request fields.
6. Empty completed-sales source differs from unavailable/stale source.
7. Cancelled orders and voided lines are excluded; refund/reversal handling is tested against the actual authoritative model.
8. Period boundaries use venue timezone and half-open interval semantics.
9. Deterministic top-10 ordering uses units descending and a stable tie-breaker.
10. Analytics output contains identifiers and safe image metadata, never embedded image bytes or payment/customer secrets.

## Dependencies / explicit blockers

- Locate and inspect the actual `horeca_ops` package and its persistence, authentication, authorization, venue-resolution and migration conventions on `develop`.
- Verify whether an authoritative completed-sale/line model exists, including void/refund semantics and stable menu item IDs.
- Only then implement the venue-scoped preference table and manager-only API using the existing Python stack.
- Cache TTLs and invalidation are deferred until the real source and write events are known; no Redis or external service is warranted at this stage.

No external services, accounts, credentials, real data, payments, deployment, or additional spending are used.
