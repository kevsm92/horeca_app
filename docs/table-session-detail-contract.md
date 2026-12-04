# Table and seating-session detail contract (design-only increment)

Status: proposed contract; not an implemented API or verified runtime behavior.
Date: 2026-12-04
Scope: read model for the Tables detail panel. This document does not add table or order persistence.

## Read model

A table detail view may show:
- venue-scoped physical table ID and display label;
- physical seat capacity (never inferred from visual floor-plan dimensions);
- occupancy state derived from an active seating session, not from a reservation alone;
- active seating-session ID, guest count and start timestamp with its recorded timezone;
- linked order lines only when an authoritative order-to-session relation exists;
- per-line item name, quantity, unit amount and line amount in integer EUR cents;
- running subtotal as the sum of verified line amounts, also in integer cents.

Do not synthesize orders, line items, guest counts, sales or totals. If a source or relation is absent, return an explicit unavailable state rather than an empty/zero value. A genuinely empty active session may have zero linked lines and a zero subtotal.

## Invariants

1. Every table, session, order and line read is scoped to the venue resolved by the authenticated server context. Never accept a client-supplied venue ID as authority.
2. A session can reference only a physical table belonging to that same venue.
3. At most one active seating session may occupy a physical table at a time. Enforce this transactionally in storage, not only in UI state.
4. Guest count must be a positive integer and no greater than the physical table capacity.
5. A table cannot be resized or have its seat count reduced below active seated guests. Visual width/height are presentation metadata and do not alter physical capacity.
6. Only verified order lines associated with the active session contribute to the displayed total. Use integer cents; do not use floating-point currency arithmetic.
7. A stale or conflicting read must not silently overwrite seating state. Mutations require an expected revision and must reject conflicts.

## Suggested response shape (illustrative, not an existing endpoint)

```json
{
  "table": {"id": "synthetic-table-01", "label": "T1", "seat_capacity": 4},
  "occupancy": {"status": "occupied", "session_id": "synthetic-session-01",
    "guest_count": 2, "started_at": "2026-12-04T18:30:00+01:00"},
  "orders": {"status": "unavailable", "items": null, "subtotal_cents": null},
  "revision": 7
}
```

The example is fictional. `orders.status=unavailable` deliberately differs from an empty verified order list.

## Failure semantics

- 401: no valid authenticated session.
- 403 or non-disclosing 404: resource is not accessible in the caller's venue/role.
- 409: expected revision is stale, table is already occupied, or capacity invariant would be violated.
- 503/unavailable source marker: order integration is not configured; do not substitute demo values.

## Acceptance checks required before implementation

- Cross-venue table/session/order IDs disclose no data.
- Two concurrent seat attempts for one table yield exactly one active session.
- Guest count above capacity and capacity reduction below occupancy are rejected.
- Unlinked or cross-session order lines are excluded.
- Decimal currency inputs are rejected at the domain boundary; totals are exact integer-cent sums.
- Missing order integration is represented as unavailable, not zero.
- UI distinguishes free, occupied, reserved, unavailable and unknown without relying on colour alone.

## Current repository limitation

The verified `develop` README describes an operational KPI slice but explicitly says it has no public HTTP endpoint. This run could not verify the underlying table/order implementation, storage schema, test suite, or authenticated API. Therefore this contract is a design artifact only; it does not claim that table details or any tests are implemented. Keep all routes private/offline until authentication, venue isolation, authorization, CSRF/session controls and focused concurrency tests are verified.
