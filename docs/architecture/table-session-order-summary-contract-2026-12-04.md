# Table-session order summary contract (2026-12-04)

Status: proposed contract only. This document does not assert that a table/order HTTP route or verified order-to-session persistence currently exists. The currently inspected `develop` README describes an operational KPI slice as framework-neutral and explicitly says it has no public HTTP endpoint. Source modules could not be enumerated through the available repository read results in this run.

## Scope

Define the read model required by the Tables detail view: a venue-authorized physical table and its active seating session, linked only to verified orders. Show guest count, item quantities and a running total in integer EUR cents. This is a read-only contract; it does not seat guests, mutate orders, capture payment, or infer occupancy.

## Invariants

- Resolve the venue from the authenticated server-side principal. Never accept a client-supplied venue identifier as authority.
- A table belongs to exactly one venue. A seating session and every linked order must belong to that same venue.
- Return only orders explicitly linked to the requested active seating session. Do not infer a link from table labels, timestamps, customer names, or proximity.
- A table with no active seating session returns an explicit empty state, not a fabricated zero-value order.
- Guest count is a non-negative integer and must reflect the recorded seating session. It is not inferred from order line count.
- Each line quantity is a positive integer (or a separately specified measured quantity if the domain already supports it); unit price and line total are integer cents. Reject floating-point monetary arithmetic.
- Compute totals from persisted, validated order lines and documented adjustments. Clearly distinguish subtotal, tax, discounts, service charges and total when those components exist. Never label order value as captured revenue.
- Exclude voided/cancelled lines from payable totals while retaining their audit history; do not silently delete them.
- A missing or inconsistent order/session association is an integrity error, not a reason to attach the order automatically.

## Suggested versioned response

```json
{
  "schema_version": 1,
  "table": { "id": "tbl_demo_01", "display_name": "T1" },
  "seating_session": {
    "id": "seat_demo_01",
    "status": "seated",
    "guest_count": 2,
    "started_at": "2026-12-04T18:20:00+01:00"
  },
  "orders": [
    {
      "id": "ord_demo_01",
      "status": "open",
      "currency": "EUR",
      "lines": [
        {
          "id": "line_demo_01",
          "name": "Synthetic soup",
          "quantity": 2,
          "unit_price_cents": 850,
          "line_total_cents": 1700
        }
      ],
      "total_cents": 1700
    }
  ],
  "summary": {
    "currency": "EUR",
    "item_count": 2,
    "order_total_cents": 1700,
    "data_status": "available"
  }
}
```

The identifiers and values above are fictional examples, not records from a live venue.

## Failure semantics

- `401`: no valid authenticated session.
- `403`: authenticated principal lacks permission for this venue/table.
- `404`: table does not exist within the principal's resolved venue (avoid cross-tenant existence leaks).
- `409`: persisted associations or monetary invariants are inconsistent.
- `503`: source unavailable; clients must render unavailable, not zero.
- Empty active session: return a successful explicit empty state.

## Focused acceptance tests required before implementation is exposed

1. A venue A principal cannot retrieve a venue B table, seating session, order, or line (including by guessing identifiers).
2. An order linked to a different session or venue is excluded and raises an integrity signal; no heuristic association is made.
3. Two lines at 850 cents with quantity 2 produce exactly 1,700 cents; fractional-cent values and float inputs are rejected at the persistence boundary.
4. Voided lines remain auditable but do not contribute to the active total.
5. A table with no active session returns an explicit empty state; missing source data is not reported as zero.
6. Guest count comes from the seating-session record and is not inferred from orders.
7. Concurrent reads during session closure return a consistent snapshot (transactional read or equivalent).
8. The route is not publicly exposed until authentication, server-derived tenant resolution, authorization, CSRF/origin policy for cookie-authenticated mutations, and secret/configuration checks are verified.

## Implementation dependency

Before coding, inspect the actual table, seating-session, order and line schemas on `develop`; reuse their identifiers and lifecycle rules rather than introducing parallel entities. Then implement the read service and focused tests in the existing Python application. Only after that should a route and frontend consumer be wired. This run could not verify those source files or execute the repository test suite, so no implementation or test pass is claimed.

## Safety and cost boundary

Synthetic fixtures only. No payment processor, payment capture, external messaging, public deployment, paid service, or production customer data. This contract is not a compliance certificate and does not authorize production use.
