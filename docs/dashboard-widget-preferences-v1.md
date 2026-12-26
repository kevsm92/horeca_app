# Dashboard widget preferences — v1 contract (2026-12-12)

Status: design contract only; no endpoint or persistence implementation is claimed.

## Scope

This increment defines the smallest persistent preference boundary for issue #5:
manager-controlled visibility of the **Recently sold (3)** and **Top 10 best sellers**
widgets. It does not create a sales feed, cache, or React UI.

## Storage

Use a venue-scoped row keyed by `(venue_id, widget_key)`:

| Field | Type | Rule |
|---|---|---|
| venue_id | trusted internal identifier | Derived from authenticated server context; never accepted as authority from request JSON |
| widget_key | enum | `recent_sales` or `top_sellers` |
| enabled | boolean | Explicit value; absence means disabled |
| revision | positive integer | Increment on each accepted change |
| updated_at | UTC timestamp | Server-generated |
| updated_by | internal actor ID | Authenticated manager/owner actor |

Enforce a unique constraint on `(venue_id, widget_key)`. Do not store product images,
sales lines, customer identifiers, or employee metrics in this preference table.

## Versioned API shape

When an authenticated Python HTTP application is available, expose under its existing
versioned API namespace:

- `GET /api/v1/dashboard/widget-preferences`: return only the two known keys and their
  enabled state/revision. An absent row is returned as `enabled: false, revision: 0`.
- `PUT /api/v1/dashboard/widget-preferences/{widget_key}`: manager/owner only.
  Request: `{"enabled": true, "expected_revision": 0}`. Response includes the new
  revision and server timestamp.

The server resolves venue membership and role from the authenticated session. Reject
unknown widget keys, non-boolean enabled values, negative/non-integer revisions, stale
expected revisions (409), unauthenticated requests (401), and insufficient role (403).
Never accept a client-supplied venue ID. Apply the same tenant predicate to reads and
writes; perform revision compare-and-swap in one database transaction.

## Widget request behaviour

The dashboard should read preferences first. A disabled widget must not trigger its
sales aggregation request. If preference retrieval fails or is forbidden, fail closed:
render neither widget and show an explicit unavailable state; do not assume enabled.
Enabled widgets may request only their own minimal aggregate payload. Empty, unavailable,
stale and forbidden sales data remain distinct. No mock values may be labelled live.

## Acceptance tests required before implementation is exposed

1. New venue defaults both widgets to disabled.
2. Manager can enable/disable within their server-resolved venue.
3. Staff/read-only role cannot mutate preferences.
4. Venue A cannot read or mutate venue B preferences, including guessed keys/IDs.
5. Two writes with the same expected revision: exactly one succeeds; the other receives
   409 and no lost update occurs.
6. Unknown keys and malformed payloads are rejected.
7. Disabled widgets cause zero aggregate-source calls.
8. Preference backend failure fails closed and does not issue widget data requests.
9. Response contains no venue secret, sales line, customer, staff, or image binary data.

## Dependencies / explicit non-claims

The current inspected develop README describes the operational KPI slice as
framework-neutral and explicitly says it has no public HTTP endpoint; auth, RBAC,
venue resolution and live source adapters remain release-gated. Therefore this contract
must not be treated as an implemented or deployable API. Before coding it, inspect the
actual Python package layout and transaction/auth primitives on develop, then add the
migration, repository/service functions, route tests and React integration in separate
verified increments. The top-10 and recent-sales data source remains blocked until a
trusted completed-sale model and refund/void semantics are verified.

Synthetic data only. No external service, payment activation, deployment, notifications,
or additional spending.
