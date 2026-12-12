# Dashboard widget preferences — v1 contract

Status: design contract only; no HTTP route or database migration is claimed by this document.
Scope: per-venue manager preference for the optional “Recently sold” and “Top 10 best sellers” dashboard widgets (issue #5).

## Security boundary

- Resolve venue identity from the authenticated server-side principal and its active venue grant. Never accept a venue ID from the request body/query as authority.
- Reads require an authenticated manager/owner role for that resolved venue. Writes require manager/owner permission; staff and cross-venue principals are denied.
- Until a Python HTTP application, session authentication, RBAC and tenant-isolation tests exist, this contract must remain offline and must not be exposed as an endpoint.
- Store no employee, guest, payment-card or image-binary data in preferences.

## Persistence model

One row per (venue_id, widget_key):
- venue_id: internal trusted venue foreign key
- widget_key: `recent_sales` or `top_sellers`
- enabled: boolean, default false (opt-in)
- revision: monotonically increasing integer, starting at 1
- updated_at: server-generated UTC timestamp
- updated_by: authenticated principal ID for audit provenance

Unique constraint: (venue_id, widget_key). Updates use compare-and-swap on expected revision; stale writes return a conflict and do not overwrite newer settings. A single transaction updates the preference and appends an audit event. No client-supplied timestamp or actor is accepted.

## Versioned API shape (future, gated)

`GET /api/v1/manager/dashboard/widget-preferences`
returns only the caller's authorized venue settings:
```json
{
  "schema_version": 1,
  "preferences": [
    {"widget": "recent_sales", "enabled": false, "revision": 1},
    {"widget": "top_sellers", "enabled": false, "revision": 1}
  ]
}
```

`PUT /api/v1/manager/dashboard/widget-preferences/{widget}`
request:
```json
{"enabled": true, "expected_revision": 1}
```
Success returns the persisted setting and incremented revision. Invalid widget/value -> 422; unauthenticated -> 401; insufficient role or venue grant -> 403; stale revision -> 409. Responses must not disclose whether another venue's records exist.

## Widget query behaviour

- Disabled widgets are omitted from downstream widget requests and response payloads, not returned as empty “success” widgets.
- Enabled widgets may be queried only after the backend has a verified completed-sale source. No synthetic sales may be labelled live.
- Recently sold is limited to three completed sale lines; top sellers is limited to ten products for a selected period. Exclude cancelled orders and voided lines; define refund/reversal treatment before enabling aggregation.
- Return stable menu item IDs and safe image references only; never embed image binaries in analytics payloads.
- Cache keys, if later introduced, must include server-resolved venue, widget, period, category and data version. Cache is disposable and never authoritative.

## Focused acceptance tests required before implementation is exposed

1. Defaults are disabled for each new venue; no cross-venue preference visibility.
2. Manager can read/update only the resolved venue; non-manager write is forbidden.
3. Unknown widget and malformed booleans are rejected.
4. Two updates with the same expected revision: exactly one succeeds; the other receives conflict.
5. Preference and audit event commit atomically; failed transaction leaves neither partial change.
6. Disabled widget is not queried; enabled widget with unavailable sales source reports unavailable, not zero.
7. No sales rows, customer identifiers, staff data or image bytes leak through preference responses.
8. No live endpoint is enabled until authentication, CSRF/origin protection for cookie-authenticated writes, authorization, secret hygiene and tenant-isolation tests are verified.

## Explicit non-goals

No sales aggregation implementation, React UI, polling, external notifications, payment integration, production data, deployment or claim of legal/operational compliance is included in this contract.
