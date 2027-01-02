# Table detail read model — bounded contract (2026-12-04)

## Scope

This increment defines the read-side contract for the table detail panel. It does not create a seating API, assign tables, mutate orders, or claim that table data is currently implemented. The repository's verified `develop` tree currently contains operational KPI aggregation but no `horeca_ops/tables.py` or table tests.

## Trust boundary

The detail view is assembled only from server-verified records already scoped to one venue. A caller-supplied table ID is a selector, never proof of venue membership. Resolve the venue from the authenticated server-side principal, then query the table, active seating session, and orders with that venue predicate in every query. If the table is absent or belongs to another venue, return the same not-found outcome; do not reveal cross-venue existence.

## Response shape (version 1)

- `table_id`: stable opaque physical-table identifier.
- `table_label`: venue-defined display label.
- `occupancy`: `available | occupied | blocked | unknown`; derive occupied only from one active seating session.
- `seating_session`: nullable object containing stable ID, guest count, seated-at timestamp (RFC 3339 with offset), and session revision.
- `orders`: only orders explicitly linked to that active session; each has stable ID, lifecycle status, and line items.
- `items`: product ID, display name snapshot, quantity, unit price in integer EUR cents, and line total in integer EUR cents.
- `running_total_cents`: sum of included non-voided line totals in integer cents. No floating-point currency.
- `currency`: `EUR`.

## Calculation and consistency rules

1. Compute each line total using integer arithmetic and the order's persisted quantity/price snapshot. Reject non-positive quantities and negative unit prices at write time; never silently coerce malformed historical rows.
2. Exclude voided/cancelled lines according to explicit order state; do not infer payment or settlement from table occupancy.
3. Include only orders linked to the active seating-session ID, not merely orders sharing a table label or table ID from a previous seating.
4. Return a consistent database snapshot for session, orders, and lines. If the backing store cannot provide snapshot consistency, mark the response unavailable rather than mixing reads across a seating transition.
5. Empty orders are a valid empty list and total zero. Missing order source is unavailable, not an empty list.
6. A closed session is not the active session. Historical details require a separate explicitly authorized query and are out of scope here.

## Required invariants before implementation

- At most one active seating session per physical table, enforced transactionally (for SQLite, a partial unique index over active sessions).
- Seating guest count must be positive and no greater than the physical table's seat capacity.
- A table cannot be resized below its active seated guest count; visual dimensions are separate from physical capacity.
- A session/order link must reference records from the same venue.
- Concurrent seat/close operations use a transaction and revision/compare-and-swap check; a stale writer receives a conflict and cannot double-seat.
- No client-provided total is trusted. The server calculates totals from persisted order lines.

## Minimal acceptance cases for the implementation increment

1. Occupied table with two verified orders: items are grouped by order and total is the exact integer-cent sum.
2. Empty active session: empty items and `0` cents.
3. Previous-session order on same table: excluded from current detail.
4. Voided line: excluded; non-voided line remains.
5. Cross-venue table/session/order identifier: indistinguishable from not found.
6. Concurrent seat attempts: exactly one active session commits.
7. Guest count above capacity or resize below seated count: rejected without changing state.
8. Stale revision: conflict, no partial write.

## Delivery boundary

This is a contract, not an implementation or compliance certification. The next code increment should add the venue-scoped persistence/read model and focused tests, only after the actual table/session schema and transaction layer are present. No public endpoint should expose this contract until authentication, authorization, CSRF, venue isolation, and negative tests are verified. All examples and future fixtures must be synthetic.
