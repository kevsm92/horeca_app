# Table details: verified order and seating-session contract

Status: architecture specification only. No table/order implementation was verified in the reachable `develop` source during this increment. This document does not claim that table details, occupancy, or order linkage are implemented.

## Scope

Provide a manager/server-authorized detail view for one physical venue table and its currently active seating session. The view may show only orders explicitly linked to that session; it must not infer linkage from a table label, guest name, time proximity, or browser state.

## Read model

`TableDetail` is keyed by `(venue_id, table_id)` and contains:

- physical table identity and display label;
- physical seat capacity from venue-owned inventory;
- current occupancy state derived from an active seating session;
- active session identifier, start timestamp (UTC instant plus venue timezone for display), and guest count;
- linked order summaries, each with stable order ID, lifecycle state, currency, integer-cent totals, and item lines;
- an explicit `as_of` timestamp and data completeness indicator.

Each item line contains stable item ID, catalog snapshot name, quantity as a positive integer or explicitly supported decimal quantity, unit amount in integer EUR cents, line total in integer EUR cents, and void/refund state. Historical order lines retain their catalog-name and price snapshots; never recalculate old totals from today's menu.

## Money rules

All persisted and returned monetary values are integer minor units with currency `EUR`. Compute line totals and session totals using checked integer arithmetic. A session total is the sum of eligible linked order line totals plus explicitly represented adjustments; do not silently include voided lines or subtract refunds twice. Tips, payments, captured revenue, and outstanding balance are separate concepts and must not be conflated with order value. Until payment records are verified, return payment status as unavailable rather than deriving it from order totals.

## Integrity and authorization invariants

1. Resolve venue scope from the authenticated server-side principal, never from a caller-supplied `venue_id`.
2. Verify table ownership and active-session ownership in the same venue before returning any details.
3. Link an order to exactly one seating session (or explicitly unassigned); a table label alone is not a foreign key.
4. Enforce at most one active seating session per physical table and prevent double seating transactionally.
5. Reject guest counts above physical seat capacity; never reduce capacity below active seated guests.
6. Read session, order headers, and lines from a consistent database snapshot.
7. Do not expose another venue's existence through differing not-found/forbidden responses.
8. Treat absent order/payment sources as unavailable, not zero.

## Suggested versioned response

```json
{
  "schema_version": "1",
  "table": {"id": "tbl_demo_01", "label": "T1", "seat_capacity": 4},
  "session": {
    "id": "seat_demo_01",
    "status": "seated",
    "guest_count": 2,
    "started_at": "2026-12-04T16:30:00Z"
  },
  "orders": [],
  "totals": {
    "currency": "EUR",
    "order_value_cents": 0,
    "payment_state": "unavailable"
  },
  "as_of": "2026-12-04T16:45:00Z",
  "completeness": "synthetic_or_unverified"
}
```

The example is illustrative synthetic data, not a live venue record. An empty order list is valid only when the source confirms there are no linked orders; otherwise return an explicit unavailable/incomplete state.

## Minimum focused tests before implementation is exposed

- cross-venue table/session/order lookup is denied;
- unassigned orders do not appear in table detail;
- orders linked to a different session on the same table are excluded;
- duplicate active seating attempts conflict under concurrent transactions;
- guest count cannot exceed physical capacity;
- voided lines and refunds are handled once;
- integer-cent totals remain exact for multiple lines and quantities;
- missing order/payment sources produce unavailable, not fabricated zero;
- read snapshot cannot mix an old session with newly linked orders.

## Dependencies and release gates

Implementation requires verified physical-table and seating-session persistence, order-to-session linkage, an authenticated Python HTTP route, server-derived venue identity, manager read authorization, and transaction-level uniqueness. The repository README currently describes operational KPI logic as framework-neutral and explicitly says no public HTTP endpoint is exposed; do not expose this read model publicly until authentication, RBAC, CSRF/origin defenses, tenant isolation, secret hygiene, and negative tests are independently verified.

No payment provider, customer communication, production data, deployment, or paid service is involved.
