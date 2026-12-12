# Manager dashboard sales widgets — configuration and read contract

Status: architecture increment; not an implementation or evidence of live sales data.
Date: 2026-12-08. Scope: the configuration/read foundation for issue #5.

## Boundary and source-of-truth

The sales database is authoritative. The existing `horeca_ops` KPI slice is described in the repository README as framework-neutral and without a public HTTP endpoint. No completed-sale/order-line source, authenticated route, menu image registry, or persistence implementation was available for inspection in this run. Therefore this contract deliberately does **not** define a fabricated sales feed or claim either widget can currently render real sales.

Keep this capability behind the existing authenticated Python application when one is recovered. Do not add a Node server, Redis, hosted service, or new paid dependency.

## Per-venue preference model

A minimal relational representation (adapt names to the verified migration conventions):

```sql
CREATE TABLE manager_dashboard_widget_preferences (
    venue_id TEXT NOT NULL,
    widget_key TEXT NOT NULL
        CHECK (widget_key IN ('recent_sales', 'top_sellers')),
    enabled INTEGER NOT NULL CHECK (enabled IN (0, 1)),
    revision INTEGER NOT NULL CHECK (revision >= 1),
    updated_at TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    PRIMARY KEY (venue_id, widget_key)
);
```

- `venue_id` is resolved from the authenticated server-side principal, never accepted as an authority-bearing client field.
- Only a venue manager/owner may change preferences. Reads require an authenticated principal with dashboard access.
- A write must use an expected revision (compare-and-swap); stale writes return a conflict and do not overwrite newer preferences.
- Missing preference rows mean the documented default, disabled, until an authorized manager enables the widget.
- Audit preference changes with actor, venue, old/new enabled state, revision and timestamp. Do not store staff/customer payloads in the preference record.

## Versioned read contract

Illustrative route, to be mounted only inside the verified authenticated Python API:

`GET /api/v1/manager/dashboard/widgets?period=today&category=all`

The server returns only enabled widget payloads. Disabled widgets are omitted, not returned as empty arrays. A response envelope may contain:

```json
{
  "schema_version": 1,
  "generated_at": "2026-12-08T12:00:00Z",
  "venue_timezone": "Europe/Brussels",
  "period": {"key": "today", "from": "2026-12-08T00:00:00+01:00", "to": "2026-12-09T00:00:00+01:00"},
  "widgets": {
    "recent_sales": {
      "status": "unavailable",
      "items": []
    },
    "top_sellers": {
      "status": "unavailable",
      "items": []
    }
  }
}
```

Allowed status values: `available`, `empty`, `unavailable`, `stale`. An unavailable source is not equivalent to zero sales. Include `source_as_of` when known; omit it when unknown. The example timestamps are illustrative only.

### Recent sales item

At most three completed sale lines, ordered by authoritative completion timestamp descending, with deterministic ID tie-break:

- stable sale-line ID;
- stable menu-item ID;
- product display name and optional safe image reference from the trusted menu catalogue;
- quantity in the source unit;
- completed timestamp with offset/UTC provenance;
- line amount in integer EUR cents, only if the authoritative source supports it.

### Top sellers item

At most ten menu items, ranked by units sold in the selected interval. Return stable menu-item ID, display name, optional trusted image reference, and units sold. Resolve ties deterministically by stable menu-item ID after descending quantity. Do not substitute revenue ranking for unit ranking.

## Filter and time semantics

- Supported periods: `today`, `yesterday`, `last_7_days`, `last_30_days`, and `custom`.
- Calendar boundaries are computed in the venue's configured IANA timezone, then converted to unambiguous instants for querying. Use half-open intervals `[from, to)`; handle DST transitions.
- Custom intervals require validated ordered boundaries and a bounded maximum span.
- Category filtering is applied only when a trusted menu-item category exists. If unsupported, reject or explicitly mark the filter unsupported; never silently imply it was applied.
- Exclude cancelled orders and voided lines. Define refund/reversal treatment from verified ledger semantics before aggregation; do not silently count refunded quantities as completed sales.

## Cache and invalidation constraints

Start without a cache until the query is measured. If later justified, use a bounded in-process disposable cache only. Cache keys must include server-resolved venue, widget, period boundaries, category, and source/version context. Candidate TTLs for measurement only: recent sales 5–10 seconds; top sellers 1–5 minutes. Invalidate affected keys after trusted completion, refund, void, or correction events. Cache is never authoritative and must not cross venue boundaries.

## Failure and authorization contract

- Unauthenticated: 401; authenticated but insufficient role: 403.
- Unknown/foreign venue identifiers supplied by a client must not alter server-resolved scope.
- Preference update with stale revision: 409.
- Source unavailable: widget status `unavailable`, not fabricated zeros.
- No completed rows in a healthy source: `empty`.
- A stale cache/source must be explicitly labelled `stale` with its source timestamp.
- Never include customer names, payment credentials, staff health/HR data, raw receipt payloads, or embedded image bytes.

## Minimum focused tests before implementation is considered complete

1. Defaults disabled; disabled widgets are omitted from reads.
2. Enabling one widget leaves the other independently disabled.
3. Non-manager preference writes fail; unauthenticated reads fail.
4. Venue scope is derived server-side; cross-venue reads/writes fail.
5. Expected-revision conflict preserves the newer preference.
6. Empty source, unavailable source and stale source remain distinct.
7. Period boundaries cover DST and use half-open intervals.
8. Cancelled orders and voided lines are excluded; refund treatment follows the verified ledger.
9. Top-10 ties are deterministic; output is capped at ten.
10. Recent sales are capped at three and ordered by trusted completion time.
11. Responses contain references, not image blobs or sensitive customer/payment data.

## Explicit blockers and next dependency

Recover and inspect the actual Python package, migrations, auth/RBAC middleware, menu catalogue identifiers, and completed-sale ledger on `develop`. Then implement the preference persistence and manager-authorized endpoints with the focused tests above. Only after a trusted completed-sale source is verified should aggregation be implemented. React presentation remains owned by the separate frontend workstream.

No deployment, external integration, real data, payment activation, customer communication, or additional spend is authorized by this increment.
