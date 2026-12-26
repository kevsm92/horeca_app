# Dashboard sales-widget configuration contract (v1)

Status: design contract only; no sales feed or HTTP endpoint is asserted to exist.
Scope: the first safe backend slice for issue #5. This document does not implement a dashboard widget, create a sales source, or authorize deployment.

## Scope and invariants

- Two independently configurable widgets: `recent_sales` (maximum 3 completed sale lines) and `top_sellers` (maximum 10 menu items).
- Preferences are venue-scoped. The authenticated server context supplies the venue identifier; a request-body, query-string, or header venue identifier is never an authorization input.
- Read and write operations require an authenticated principal with manager/owner permission for the resolved venue. Deny by default. A disabled widget is omitted from the response, not returned with a fabricated empty payload.
- Preferences are configuration, not sales facts. A preference record must never make unavailable sales data appear as zero or live.
- No customer identity, payment credential, full receipt, or image bytes belong in widget payloads.

## Persistent preference record

Logical SQLite table (migration to be added with the implementation):

```sql
CREATE TABLE dashboard_widget_preferences (
    venue_id TEXT NOT NULL,
    widget_key TEXT NOT NULL CHECK (widget_key IN ('recent_sales', 'top_sellers')),
    enabled INTEGER NOT NULL CHECK (enabled IN (0, 1)),
    updated_at TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision >= 1),
    updated_by TEXT NOT NULL,
    PRIMARY KEY (venue_id, widget_key)
);
```

The implementation must write both widget records transactionally on a settings update, use a server-generated UTC timestamp, and increment the revision under a write transaction. Missing rows use documented defaults (both disabled); do not infer enablement. A stale expected revision returns a conflict and changes nothing. The database connection and venue ID must come from trusted application context, not client-controlled paths.

## Configuration API shape

Illustrative versioned routes; align names with the authenticated Python application when its route registry is inspected:

- `GET /api/v1/dashboard/widget-preferences`
- `PUT /api/v1/dashboard/widget-preferences`

GET response:

```json
{
  "schema_version": 1,
  "revision": 3,
  "widgets": {
    "recent_sales": {"enabled": false},
    "top_sellers": {"enabled": true}
  }
}
```

PUT request:

```json
{
  "expected_revision": 3,
  "widgets": {
    "recent_sales": {"enabled": true},
    "top_sellers": {"enabled": true}
  }
}
```

Reject unknown widget keys, non-boolean values, missing expected revision, negative revisions, and oversized/malformed JSON. Do not accept a venue identifier in either body. Return 409 on revision conflict; return 403 for authenticated users lacking venue manager permission. Never leak whether another venue's preference row exists.

## Widget data contract (only after a trusted source is verified)

The dashboard data read must consult enabled preferences first and fetch only enabled widgets. Suggested response envelope:

```json
{
  "schema_version": 1,
  "generated_at": "2026-12-08T12:00:00Z",
  "widgets": {
    "top_sellers": {
      "status": "unavailable",
      "source": null,
      "as_of": null,
      "items": []
    }
  }
}
```

Allowed statuses: `available`, `empty`, `stale`, `unavailable`. Missing source data is `unavailable`, never an empty successful result. A verified source with zero qualifying rows is `empty`. Include only enabled widgets; disabled keys are absent. An available recent-sale line may contain stable sale-line ID, stable menu-item ID, product name, quantity, integer-cent EUR unit/line price where authoritative, completed timestamp, and a safe menu image reference. Top-seller rows may contain stable menu-item ID, name, units sold, and a safe menu image reference. No image blobs or arbitrary external URLs.

## Aggregation semantics and blockers

- The source of truth must be an existing, verified completed-sales ledger. Do not derive sales from submitted orders, browser demo state, kitchen tickets, or captured-payment totals.
- Exclude cancelled orders and voided lines. Define refund/reversal handling before counting units or value; do not silently count reversed sales.
- Recent sales are ordered by authoritative completion timestamp descending, then stable sale-line ID for deterministic ties; return at most three.
- Top sellers are ordered by units descending, then stable menu-item ID ascending for deterministic ties; return at most ten.
- Date windows use the venue's configured IANA timezone and explicit half-open local-date boundaries converted to UTC. Custom ranges require validated start/end and a bounded maximum period.
- Category filtering is applied only if a verified menu category relation exists. Otherwise the filter is unsupported, not silently ignored.
- Cache is not part of this first slice. If later added, keys must include resolved venue, widget, period, category and source revision; cache is disposable and never authoritative. Invalidate after trusted completion, refund, void, or correction events.

## Required focused tests before implementation can be considered complete

1. Defaults are disabled and disabled widgets are omitted.
2. Enabling one widget does not enable the other; updates are venue-isolated.
3. Manager/owner can update; staff and anonymous callers cannot.
4. Client-supplied venue identifiers cannot cross tenant boundaries.
5. Expected-revision conflicts are atomic and do not overwrite newer preferences.
6. Malformed keys/types and unknown schema versions are rejected.
7. No source, empty source, stale source and available source remain distinct.
8. Cancelled orders, voided lines and refunds follow explicit semantics; ties are deterministic.
9. Payloads contain references, not image bytes or arbitrary URLs.
10. No synthetic fixture is labelled live and no unavailable source is represented as zero.

## Current implementation boundary

The verified `horeca_ops.OperationalStats` module provides framework-neutral operational metrics, but the inspected source does not establish a completed-sales ledger, dashboard preference persistence, authenticated HTTP routes, or venue RBAC. Therefore this increment deliberately records the versioned contract and blocks aggregation implementation until those dependencies are verified. No public endpoint or external integration is introduced.
