# Table details: order-to-seating-session read contract

**Milestone date:** 2026-12-04  
**Status:** architecture increment; implementation is blocked pending verified order and seating-session source inspection.  
**Data policy:** fictional/synthetic fixtures only. No guest or production data.

## Objective

Define the minimum trustworthy table-detail projection linking an already verified order to its physical table and active seating session. This is a read-model contract, not a new order-submission or seating mutation API.

## Required projection

Each table detail response is scoped to the server-resolved venue and contains:

- `table_id`: stable physical inventory identifier;
- `table_label`: venue-local display label;
- `occupancy_status`: `available`, `occupied`, or `unknown` (never infer availability from missing data);
- `active_session`: nullable object with stable session ID, guest count, opened-at timestamp with offset, and session revision;
- `orders`: only orders explicitly linked to this table and active session, each with stable order ID, status, created-at timestamp with offset, and integer-cent EUR totals;
- `items`: stable item ID, product snapshot/name, quantity, unit price in integer cents, and line total in integer cents;
- `totals`: subtotal, tax and total in integer cents, with currency fixed to EUR for this contract version.

No floating-point money values. Preserve product name and price snapshots on the order; do not silently reprice historical items from the current menu.

## Integrity rules

1. A table, seating session, order and every returned line item must belong to the same server-derived venue.
2. An order appears only when its persisted table and active-session foreign keys match the requested table/session. Do not join by display label.
3. Do not synthesize a session or infer an order-table association from timestamps, guest counts, or UI state.
4. A closed, cancelled, or otherwise inactive session is not presented as currently occupied. If source state is inconsistent, return an explicit conflict/unknown state and omit untrusted totals.
5. Calculate line totals with integer arithmetic and validate `quantity > 0`, `unit_price_cents >= 0`; verify subtotal equals the sum of line totals. Tax and total must reconcile according to the persisted order snapshot's documented rounding policy.
6. Read operations must not mutate seating, orders, stock, payments or table capacity.
7. Do not expose customer names, contact details, payment credentials, or staff HR fields in this projection.

## Proposed versioned route

`GET /api/v1/tables/{table_id}/details`

The route must remain unavailable until the Python HTTP application has authenticated session middleware, server-derived venue context, manager/FOH read authorization, CSRF/origin protections appropriate to cookie-authenticated requests, and negative tenant-isolation tests. A framework-neutral domain query may be implemented first, but it must not be exposed as an unauthenticated public endpoint.

Suggested response envelope:

```json
{
  "schema_version": 1,
  "table": {
    "id": "tbl_demo_01",
    "label": "T1",
    "occupancy_status": "occupied"
  },
  "session": {
    "id": "seat_demo_01",
    "guest_count": 2,
    "opened_at": "2026-12-04T18:30:00+01:00",
    "revision": 3
  },
  "orders": [
    {
      "id": "ord_demo_01",
      "status": "accepted",
      "created_at": "2026-12-04T18:42:00+01:00",
      "items": [
        {
          "id": "line_demo_01",
          "name": "Synthetic soup",
          "quantity": 2,
          "unit_price_cents": 850,
          "line_total_cents": 1700
        }
      ],
      "subtotal_cents": 1700,
      "tax_cents": 0,
      "total_cents": 1700,
      "currency": "EUR"
    }
  ]
}
```

The example is illustrative synthetic data, not a claim that the current repository contains these records or schema.

## Focused acceptance tests required before implementation is considered complete

- Correct table/session/order association; unrelated table orders never appear.
- Cross-venue table ID and guessed order ID return non-disclosing not-found/forbidden behavior.
- Missing table, no active session, no linked orders, and inconsistent session state remain distinct.
- Multiple orders and line items aggregate exactly in integer cents.
- Zero-priced modifiers, quantity validation, and large integer totals do not introduce float rounding.
- Historical order snapshots remain unchanged after menu price/name edits.
- Concurrent session closure/reassignment cannot produce a mixed snapshot; use a consistent database transaction/read snapshot.
- Response includes no guest PII, staff HR data, or payment secrets.
- Read endpoint is denied without authentication and without the required venue role; no mutation occurs.

## Dependency and implementation gate

The available repository evidence confirms a README-level operational KPI note and a frontend roster commit, but does not establish the current Python order/table schema, HTTP framework, authentication middleware, or latest `develop` head. Therefore this increment deliberately stops at the contract. Before coding, inspect the current `develop` tree and relevant Python order, table, seating-session, auth and test modules; adapt names and transaction boundaries to those verified sources. Do not create a parallel model or route based on this illustrative contract.

## Release boundary

No public endpoint, deployment, live POS integration, payment processing, or real venue data is authorized by this milestone. Keep `main` unchanged; integrate only through the normal reviewed develop-to-main process.
