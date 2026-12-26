# Dashboard widget preference contract — 2026-12-08

## Bounded increment

Define the per-venue preference boundary for the two optional dashboard widgets requested in issue #5:
- `recent_sales`: at most three latest completed sale lines.
- `top_sellers`: at most ten products ranked by units sold.

This is a contract decision only. No sales feed, widget endpoint, cache, database migration, or UI is claimed implemented by this document.

## Persistence model

Use one row per (server-resolved venue, widget key):

| Field | Type | Rule |
|---|---|---|
| venue_id | opaque venue key | Derived from authenticated principal; never accepted as authority from request JSON |
| widget_key | enum | `recent_sales` or `top_sellers` only |
| enabled | boolean | Explicit opt-in; absent row defaults disabled |
| revision | positive integer | Monotonic optimistic-concurrency token |
| updated_at_utc | timestamp | Server-generated, timezone-aware UTC |
| updated_by | actor reference | Authenticated manager/owner audit identity |

Unique constraint: `(venue_id, widget_key)`. Preference writes must be transactional and compare an expected revision; stale revisions return conflict without overwriting the newer value. Do not store arbitrary widget configuration blobs or client-provided timestamps.

## Read and write authorization

- Read preferences only after authentication and venue resolution.
- Only venue managers/owners may change preferences; staff and anonymous callers are denied.
- A request may name a widget key but cannot supply or override venue scope, actor, revision outcome, or update timestamp.
- Unknown widget keys and non-boolean `enabled` values fail closed.
- Disabled widgets are omitted from the requested-widget set before any sales query is issued; do not query then hide the result.
- Return only preference state and revision from this slice. No sale/customer/staff details belong in preference responses.

## Widget response envelope (future read contract)

```json
{
  "schema_version": 1,
  "venue_timezone": "Europe/Brussels",
  "period": {"kind": "last_7_days", "from": "2026-12-01T00:00:00+01:00", "to": "2026-12-08T00:00:00+01:00"},
  "widgets": {
    "recent_sales": {"status": "disabled"},
    "top_sellers": {"status": "unavailable", "reason": "sales_source_not_verified"}
  },
  "as_of_utc": "2026-12-08T00:00:00Z",
  "is_live": false
}
```

The example is illustrative, not a fixture or a claim that the sales source exists. In a real response, omit disabled widget payloads entirely; the status above documents the state vocabulary only. Enabled widgets must distinguish `available`, `empty`, `unavailable`, and `stale`. Never convert unavailable to zero. Do not label offline or synthetic values live.

## Sales-source gate

Before implementing either aggregate, identify a trusted completed-sale source with stable menu-item IDs and event timestamps. Exclude cancelled orders and voided lines. Define refund/reversal treatment before ranking or displaying value; do not equate order value with captured revenue. Aggregate in Python, scoped by server-derived venue and venue-local period boundaries. Return product image references only from the trusted menu catalogue; analytics must not embed image bytes or arbitrary URLs.

## Cache contract (deferred until measured)

No cache is needed for the preference slice. If later introduced, keys must include venue, widget, period, category and source/version watermark. Preferences must be checked before cache lookup. Invalidate affected aggregates on completion, refund, void or correction. A cache miss or expiry must not change source truth. Avoid Redis or external services; profile first and use bounded local infrastructure only.

## Focused acceptance tests required with implementation

1. Missing preference defaults disabled; enabled preference includes only its widget in the requested set.
2. Disabled widget causes zero calls to its sales aggregation function.
3. Anonymous, staff-role, missing-venue and cross-venue attempts are denied.
4. Unknown keys, string booleans, malformed revisions and stale expected revisions fail without mutation.
5. Concurrent updates cannot silently overwrite one another; revision increments exactly once per successful write.
6. Preference response contains no sales rows, customer identifiers, employee data or image URLs.
7. Enabled widget with no verified source reports unavailable, not an empty list or numeric zero.

## Dependencies and release boundary

The current dashboard composition is an offline, non-live snapshot and the privacy contract requires server-derived venue scope. The current repository state inspected for this increment does not establish a trusted completed-sales source or a public authenticated HTTP route. Therefore this contract does not enable public access, real venue data, sales reporting, or deployment. Implement storage and tests only after the actual backend persistence/auth boundary is identified and executable focused tests can be run.

Related: GitHub issue #5 (dashboard widgets), issue #4 (manager dashboard and roster).
