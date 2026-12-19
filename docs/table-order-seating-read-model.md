# Table details: order-to-seating read-model contract

Status: design-only increment, 2026-12-04. This contract is not an implemented endpoint.

## Scope

Expose the detail view for one currently seated physical table: verified seating session, guest count, associated accepted orders, item quantities and running total. Money is integer EUR cents. This does not create orders, change seating, settle bills or integrate payments.

## Proposed read model

A venue-authorized read should return:

- `table_id`, stable venue-scoped physical table identifier and display label;
- `seating_session_id`, session status and server-recorded seated timestamp;
- `guest_count`, validated against the physical table's seat capacity;
- `orders[]`: stable order ID, source/status, created timestamp, and item lines;
- each item line: stable menu-item ID, snapshot name, quantity (positive integer), unit price cents and line total cents;
- `currency: "EUR"`, `subtotal_cents`, and an explicit total definition.

Order lines must retain price/name snapshots so later menu edits cannot rewrite historical table details. Compute line totals and aggregates with integer arithmetic; reject overflow and inconsistent persisted totals. Do not mix pending carts, rejected/voided lines, or unrelated tables into the displayed accepted-order total. If tax, discounts, service charges or tips are not represented by verified domain data, label the value as an order subtotal rather than a payable balance.

## Association and isolation invariants

1. Resolve venue from the authenticated server-side principal, never from a caller-supplied venue ID.
2. Every table, seating session, order and line must belong to that same venue; enforce this in trusted storage queries and foreign-key constraints, not only in UI filtering.
3. An order is associated through an explicit seating-session reference. Never infer association from a table label, time proximity or client-supplied display name.
4. A closed/replaced seating session must not inherit orders from a later session at the same physical table.
5. The read is observational: no seating mutation, stock deduction, payment, notification or external side effect.
6. Return forbidden/not-found without leaking whether another venue's identifiers exist.

## Concurrency and consistency

Read the session and its eligible orders/lines from one database snapshot/transaction. A concurrently reassigned table must not produce a mixed response containing the old session and new session's orders. Include a server-generated `as_of` timestamp and a session revision if the existing domain supports revisions. Do not invent a revision from client state.

## Contract and focused tests required before implementation

- authorized manager/staff read succeeds for own venue;
- unauthenticated and insufficient-role reads fail;
- foreign-venue table, session, order and line references reveal no data;
- explicit session association excludes adjacent sessions at the same table;
- accepted, pending, voided and rejected order states follow the documented inclusion rule;
- quantity must be a positive integer; negative, fractional and zero values fail validation;
- line and aggregate totals use integer cents and remain consistent after menu price changes;
- concurrent seating reassignment cannot mix session data;
- missing/unknown source data is represented as unavailable, never as a fabricated zero.

## Integration gate

Before coding, recover the actual Python domain/storage source and its test command from `develop`. The current verified repository README describes a framework-neutral operational KPI slice and says there is no public HTTP endpoint; the attempted expected Python source paths were absent. Therefore this contract intentionally does not introduce an unverified framework, schema, route or authentication mechanism.

## Safety boundary

Synthetic data only; €0 spend; no production deployment, customer/staff data, payments or external integrations. Main remains the reviewed stable branch and must not be changed by this increment.
