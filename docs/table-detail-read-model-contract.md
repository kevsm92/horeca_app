# Table detail read model — implementation contract

**Status:** architecture increment; not an implementation claim.  
**Date:** 2026-12-04  
**Data policy:** fictional fixtures only; no payment capture, guest identity, or production data.

## Scope

Define the read contract for the table detail panel: a table's current seating session, verified linked orders, line items and integer-cent running total. This is deliberately separate from table assignment, floor-plan editing, and payment execution.

The repository's current README describes the manager KPI slice as framework-neutral and explicitly says it does not expose a public HTTP endpoint. The available repository snapshot did not expose a verifiable table/order implementation or runnable test harness during this increment. Therefore this document records the safe contract and acceptance cases; it does not assert that a route, database migration, or tests already exist.

## Read model

A table detail response is scoped by a server-resolved venue and a physical table ID:

- `table_id`, `table_label`, `capacity`
- `occupancy_status`: `available | seated | closing | unknown`
- `active_seating_session`: nullable object containing `session_id`, `guest_count`, `seated_at`, `status`
- `orders`: only orders explicitly linked to this active session; each has stable `order_id`, `status`, `created_at`, and line items
- line item: stable `line_id`, `name_snapshot`, positive integer `quantity`, `unit_price_cents`, `line_total_cents`
- `subtotal_cents`, `adjustments_cents` (signed, separately itemized), `total_cents`, `currency: EUR`
- `as_of`: server-generated timestamp and `data_status`: `available | unavailable`

Do not include card data, payment credentials, customer contact details, or inferred guest identity. Do not label an order value as captured revenue.

## Calculation and consistency rules

1. Monetary values are integer cents. Reject floats, NaN, negative quantity, and overflow; compute each line total as quantity × unit price using checked integer arithmetic.
2. Sum only persisted order lines belonging to the active seating session. Never infer association from table label, proximity, or matching timestamps.
3. Snapshot item name and unit price at order time so later menu edits cannot rewrite historical table details.
4. A closed/cancelled seating session is not the active session. Historical orders remain historical and must not silently appear in the current bill.
5. The response is a consistent database snapshot. A concurrent seat/close/order mutation must not produce a mixture of pre- and post-commit values.
6. Empty session is a valid empty state with zero totals; missing/unavailable source is not equivalent to zero.

## Authorization and isolation

- Authenticate before reading any table detail.
- Resolve venue membership and permission on the server; never accept a client-supplied venue ID as authority.
- Query table, session, order and line-item rows under the same resolved venue predicate. Enforce relational ownership with composite keys/constraints where supported.
- Deny cross-venue IDs without revealing whether the foreign resource exists.
- Manager/staff read permissions must be explicit and least-privilege. This contract does not authorize public QR reads.
- No endpoint should be exposed publicly until session security, CSRF/origin policy, authorization, tenant isolation and secret hygiene are verified.

## Acceptance test matrix (to implement with the owning persistence/API slice)

| Case | Expected result |
|---|---|
| Active session, two verified orders | Only linked orders and correct cent totals |
| No active session | Empty session and zero totals, explicitly available |
| Unknown table in own venue | Not found |
| Table belonging to another venue | Denied/not found; no data leakage |
| Order linked to another session | Excluded |
| Menu item renamed after order | Historical name/price snapshot unchanged |
| Quantity zero/negative or fractional cents | Rejected at write boundary |
| Concurrent order insert and read | Snapshot-consistent totals |
| Session closed during read | One consistent pre- or post-close snapshot |
| Source/database unavailable | Explicit unavailable error; never fabricated zero |
| Unauthorized staff role | Forbidden |
| Duplicate order event | No duplicate line/order contribution (idempotent write invariant) |

## Dependencies and next implementation slice

1. Verify and recover the Python persistence/domain source and its tests on `develop`.
2. Confirm physical table, seating-session, order and line-item foreign-key model.
3. Implement a transactionally consistent venue-scoped query/read model and unit tests.
4. Add authenticated route only after the security gates above are demonstrably met.
5. Connect the existing React table detail view only after a real versioned contract and end-to-end test exist.

No deployment, external integration, payment activation, or spending is part of this milestone.
