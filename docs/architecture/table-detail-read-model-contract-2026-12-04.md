# Table detail read model — implementation contract

**Status:** architecture increment only; source implementation and automated execution were not possible in this run because the repository tree/API source files could not be enumerated or fetched through the available GitHub connector. This document is not evidence that a table-details screen or endpoint exists.

## Scope

Define the read contract for the table-details milestone: show the active seating session, its verified linked orders, item quantities, guest count, occupancy and running total. This is a read-model contract only. It must not create orders, seat guests, capture payment, or mutate table state.

## Trust and ownership

- Resolve the venue from the authenticated server-side principal. Never accept a client-supplied venue identifier as authority.
- Read only orders explicitly linked to the requested venue's table and active seating session. Do not infer a link from table labels, timestamps, or matching guest counts.
- Require an authorized FOH/manager role for the venue. Return a non-enumerating not-found response for cross-venue IDs.
- The active seating session is the scope boundary. Historical orders remain historical and must not silently appear in a later seating session at the same physical table.
- An order is included only when its persisted table/session foreign keys agree with the requested session. Missing or inconsistent links are surfaced as unavailable/integrity errors, never guessed.

## Response shape (versioned contract)

```json
{
  "session_id": "synthetic-session-id",
  "table_id": "synthetic-table-id",
  "guest_count": 3,
  "occupancy": "occupied",
  "currency": "EUR",
  "orders": [{"order_id":"synthetic-order-id","status":"accepted","items":[{"item_id":"synthetic-line-id","name":"Soup of the day","quantity":2,"unit_price_cents":750,"line_total_cents":1500}],"total_cents":1500}],
  "running_total_cents": 1500,
  "as_of": "2026-12-04T19:00:00+01:00"
}
```

The example is fictional. All monetary values are integer euro cents; no floating-point arithmetic or client-calculated totals are authoritative. `running_total_cents` is derived server-side from eligible persisted order lines under a documented inclusion policy. Voided/cancelled lines must be excluded consistently; discounts, service charges, tips and tax treatment must be explicit before inclusion. Never label order value as captured revenue.

## Consistency and concurrency

- Read session, table, orders and lines in one database read transaction/snapshot.
- A session must belong to the requested table and venue; enforce foreign keys and venue-scoped predicates on every join.
- If the seating session closes or changes during a concurrent request, return a coherent snapshot or a conflict/stale indicator; do not combine rows from different snapshots.
- Never create a second active seating session as a side effect of this read.
- Order assignment/movement belongs to a separately authorized write workflow with optimistic revision checks and conflict handling.

## Minimal acceptance tests required before implementation is considered complete

1. Correct active session returns only linked orders and line quantities.
2. Integer-cent line and running totals are exact, including multiple quantities and multiple orders.
3. A previous session's orders at the same physical table are excluded.
4. A foreign venue's table/session/order IDs disclose no data.
5. Missing, mismatched or orphaned table/session links fail closed.
6. Voided/cancelled order policy is applied deterministically.
7. Concurrent session close/reassignment cannot yield a mixed snapshot.
8. Empty active session returns an explicit empty order list and zero total (not unavailable).
9. Unavailable source data is distinguishable from a genuine zero.
10. Read endpoint does not mutate rows or emit payment/order side effects.

## Deferred dependencies

- Verify the actual Python HTTP framework, authentication/session middleware, venue resolver and RBAC implementation before choosing a route.
- Verify the physical table and seating-session schema and order foreign keys before implementing joins.
- Implement against the existing Python persistence layer; do not introduce Node/Express or a second database.
- Add contract and integration tests in the repository's actual test harness, then perform authenticated React-to-Python verification in coordination with the frontend work.
- Do not expose a public endpoint until authentication, CSRF, tenant isolation, authorization, secret hygiene and relevant tests have passed.

## Run evidence

- Inspected `develop` README: it describes a framework-neutral `horeca_ops` KPI slice and explicitly says it has no public HTTP endpoint; it does not enumerate source paths.
- Inspected `main` README: it remains the initialization baseline and does not contain this document.
- No application source or test suite was changed or executed in this increment.
- Synthetic data only; no external integrations, payments, customer communications, deployment or spending.