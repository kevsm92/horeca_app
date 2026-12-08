# Manager dashboard widget preferences — v1 contract (2026-12-08)

Status: design increment only. This contract does not enable a widget, expose an endpoint, or assert that completed-sale data is available.

## Scope

Persist two independent manager-dashboard visibility preferences:

- `recent_sales`: latest three completed sale lines.
- `top_sellers`: ten best-selling menu items for a selected period.

The preferences are per venue. A missing row means both widgets are disabled (privacy- and load-conservative default); a disabled widget must not be queried, serialized, cached, or rendered. Enabling a widget is a manager/owner action, not a public diner preference.

## Storage contract

Use the application's existing SQLite connection/migration mechanism; do not create a second database or add a service.

```sql
CREATE TABLE IF NOT EXISTS manager_dashboard_widget_preferences (
    venue_id TEXT NOT NULL,
    widget_key TEXT NOT NULL CHECK (widget_key IN ('recent_sales', 'top_sellers')),
    enabled INTEGER NOT NULL CHECK (enabled IN (0, 1)),
    revision INTEGER NOT NULL CHECK (revision >= 1),
    updated_at TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    PRIMARY KEY (venue_id, widget_key)
);
```

- `venue_id` is derived from the authenticated server-side session. Never accept it as an authorization selector from the request body or query string.
- `updated_by` is the authenticated actor identifier; it is audit provenance, not a display field.
- Store timestamps as timezone-aware UTC ISO-8601 values.
- Updates use an expected revision (compare-and-swap); a stale revision returns conflict and leaves the row unchanged. First insert starts at revision 1. A successful update increments revision exactly once.
- Use one transaction for the preference write and audit record if the existing audit facility supports atomic writes. Do not silently drop audit provenance.

## HTTP contract to add behind the existing authenticated Python WSGI boundary

`GET /api/v1/manager/dashboard/widgets`

Returns only the preference state for the session-resolved venue:

```json
{
  "schema_version": 1,
  "widgets": {
    "recent_sales": {"enabled": false, "revision": 0},
    "top_sellers": {"enabled": false, "revision": 0}
  }
}
```

`PUT /api/v1/manager/dashboard/widgets/{widget_key}`

Request body: `{"enabled": true, "expected_revision": 0}`.

- Accept only the two enumerated widget keys, a JSON boolean (not integer 0/1), and a non-negative integer revision (not boolean).
- Require an authenticated manager or owner role. Staff and unauthenticated callers cannot read or change manager preferences.
- Derive venue scope from the session; ignore/reject any supplied tenant selector.
- Return the new revision on success; return conflict for stale revisions, forbidden for insufficient role, and validation error for malformed or unknown fields.
- Never reveal whether another venue has a preference row.

## Payload gating and data dependencies

The dashboard composition layer first reads preferences, then invokes only enabled widget providers. A disabled widget provider must receive zero calls. A preference does not imply data availability.

- Recent sales requires a verified completed-sale-line source, stable menu item identifiers, and trustworthy completion timestamps.
- Top sellers requires the same source plus deterministic aggregation and tie-breaking.
- Exclude cancelled orders and voided lines. Define refund/reversal semantics before counting units or value.
- Keep captured revenue distinct from order value. Do not fabricate historical values or substitute synthetic fixtures in a response marked verified.
- If the completed-sale source is absent or untrusted, return an explicit unavailable state; do not report an empty list or zero as if data were verified.
- Reference menu image identifiers/approved image URLs only; do not embed image bytes or expose filesystem paths in analytics payloads.

## Required focused tests before implementation is exposed

1. No preference row defaults both widgets to disabled.
2. Enabling/disabling one widget does not change the other.
3. Manager/owner allowed; staff and unauthenticated denied.
4. Venue A cannot read or mutate venue B, including with a forged body/query `venue_id`.
5. Revision compare-and-swap rejects stale writes and concurrent updates cannot overwrite silently.
6. Disabled provider is not called and its payload is omitted.
7. Missing sale source is unavailable, not zero/empty/verified.
8. Cancelled orders and voided lines excluded; refund handling explicitly tested before release.
9. Response contains no customer identifiers, payment credentials, embedded image data, or cross-venue information.

## Delivery boundary and next dependency

This repository currently has a Python WSGI manager operational-metrics route and role/venue tests, but this document alone does not establish that a completed-sales ledger or product-level sale-line source exists. The next implementation increment should inspect the actual SQLite migration/connection and audit patterns, add the preference repository plus unit tests, then mount the two routes under the authenticated manager boundary. Do not wire either sales widget until its source-of-truth dependency is verified.

No React styling, public deployment, external integration, customer communication, payment activation, or non-synthetic data is introduced by this contract.
