# Manager dashboard widgets — v1 contract (design checkpoint)

Status: contract only; no HTTP route, persistence, cache, or sales feed is claimed to exist.
Date: 2026-12-09

## Scope

This contract supports the optional **Recently sold (3)** and **Top 10 best sellers** widgets tracked by issue #5. It is deliberately separate from the operational KPI aggregator. It does not create sales facts or infer captured revenue from order value.

## Trust boundary

- The authenticated server resolves the venue from the session; clients never choose a venue scope.
- Only a manager/owner permission may read or change widget preferences.
- Every preference, query, cache key, and source read is scoped by that server-resolved venue.
- Until a trusted completed-sale source and authorization layer exist, responses must be unavailable and the widgets must remain hidden; synthetic examples must be explicitly labelled as demo data.
- No public endpoint is authorized by this document.

## Preference model

Logical record: `venue_widget_preference(venue_id, widget_key, enabled, updated_at, updated_by)`.

- `widget_key` is one of `recent_sales` or `top_sellers`.
- `enabled` is a strict boolean; default is disabled.
- Unique key: `(venue_id, widget_key)`.
- Preference writes require manager/owner authorization and an expected revision (or equivalent compare-and-swap) to prevent lost updates.
- An omitted preference is disabled. A disabled widget is not queried and is omitted from the response, rather than returned as an empty list.

## Read contract

Illustrative versioned shape (not an implemented route):

```json
{
  "schema_version": 1,
  "generated_at": "2026-12-09T12:00:00Z",
  "venue_timezone": "Europe/Brussels",
  "widgets": {
    "recent_sales": {
      "status": "available",
      "source_as_of": "2026-12-09T11:59:55Z",
      "items": [
        {
          "sale_line_id": "synthetic-line-001",
          "menu_item_id": "synthetic-menu-001",
          "name": "Example dish",
          "quantity": 1,
          "sold_at": "2026-12-09T11:58:00Z",
          "unit_price_cents": 1250,
          "currency": "EUR",
          "image_ref": null
        }
      ]
    }
  }
}
```

The example is illustrative only and must never be rendered as live data. The real response includes only enabled widgets. A widget status is one of `available`, `empty`, `unavailable`, or `stale`; transport/authentication errors remain HTTP errors (including forbidden). Missing source data is not zero and is not an empty result.

## Aggregation semantics

- Recently sold means the three latest eligible completed sale lines, ordered by authoritative completion timestamp descending, with a stable sale-line ID tie-breaker.
- Top sellers ranks by sum of eligible quantity over the selected period. Define deterministic ties by stable menu-item ID.
- Exclude cancelled orders and voided lines. Refunds/reversals must be represented explicitly and netted according to a documented accounting policy before this widget can be called authoritative.
- Order value and captured revenue are different measures. Do not label order value as revenue or infer successful capture from an order status.
- Use integer minor units for money. Never use floating-point currency.
- Return a safe menu image reference only; never embed image bytes or arbitrary user-controlled URLs in analytics payloads.
- Periods are evaluated in the venue timezone. Custom ranges require bounded start/end values and a maximum range enforced server-side.

## Cache and invalidation constraints

Caching is optional and must not become the source of truth. If introduced, keys include venue ID, widget key, normalized period, category filter, and source revision/version. Initial measurement candidates only: recent sales 5–10 seconds; top sellers 1–5 minutes. Invalidate affected entries after trusted sale completion, refund, void, or correction events. Never share cache entries across venues. Do not add Redis or another service dependency.

## Required focused tests before implementation is exposed

1. Disabled preference causes no source query and omits the widget.
2. Missing preference defaults disabled; enabled preference is venue-scoped.
3. Unauthorized preference reads/writes are rejected; cross-venue access is denied.
4. Missing source is unavailable, zero eligible lines is empty, and stale source is stale.
5. Stable ordering and deterministic ranking/tie behavior.
6. Cancelled orders and voided lines are excluded; refund/reversal semantics are covered.
7. Period boundaries respect venue timezone, including daylight-saving transitions.
8. Cache keys isolate venue/filter/period; invalidation follows sale, refund, void, and correction.
9. Image metadata is reference-only and sanitized.
10. No demo fixture is labelled live and no order value is labelled captured revenue.

## Release gate / current dependency

The repository README describes operational statistics as framework-neutral and explicitly says no public HTTP endpoint exists. A verified completed-sales source, persistent preference store, authenticated Python route, venue RBAC, and React contract integration have not been verified in this checkpoint. Implement the preference persistence and disabled-widget omission first, behind the existing trusted Python application boundary once that boundary is verified. Do not fabricate sales data to unblock the widgets.

## Safety and cost

Synthetic data only; €0 additional spend. No payment activation, transactions, external communications, deployment, or production customer/staff data. This document is not a compliance certificate or authorization to expose an endpoint.
