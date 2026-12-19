# Table details: verified order summary contract

Status: design increment only; no table/order persistence or HTTP endpoint is asserted by this document.

## Purpose

Define the read model required by the Tables detail panel: a seated table's active seating session, verified linked orders, item quantities and an exact running total. This is a contract boundary for a later implementation, not a claim that the current repository already supplies these records.

## Read model

A detail response is scoped to the authenticated venue and one physical table:

- `table_id`, `table_label`, `capacity`, and occupancy state from the venue's physical inventory;
- active `seating_session_id`, `seated_guest_count`, `seated_at`, and session revision;
- zero or more linked order summaries, each with stable order ID, order state, creation timestamp and revision;
- item rows grouped by stable menu-item ID and an immutable display-name snapshot, with positive integer quantity and integer `unit_price_cents`;
- `line_total_cents` and `running_total_cents`, both integer EUR cents.

Do not calculate money with binary floating point. For each line, require
`line_total_cents = quantity * unit_price_cents`; the running total is the sum of included, non-voided line totals. Tips, payments, refunds and captured revenue are deliberately excluded from this table-order subtotal.

## Linkage and consistency invariants

1. A table belongs to exactly one venue. Every session and order link must resolve within that same venue; never accept a client-supplied venue as authority.
2. Only an order explicitly linked to the active seating session appears. Do not infer linkage from a table label, proximity or current occupancy.
3. A session must reference an existing physical table. The seated guest count must be positive and no greater than the physical seat capacity.
4. A table can have at most one active seating session. A concurrent read should return one coherent snapshot, not combine items from different revisions.
5. Voided/cancelled lines are excluded from the subtotal but remain available to authorized audit/history views. Unknown order or line states fail closed rather than silently counting as valid.
6. Empty linked-order sets produce an explicit zero subtotal; missing/unavailable order storage is an error/unavailable state, never a fabricated zero.
7. Order item display names and prices are snapshots at order time; later menu edits must not rewrite historical table totals.

## Suggested response semantics

- `200`: authorized detail, including an explicit empty order list and zero subtotal.
- `404`: table does not exist in the authenticated venue (avoid cross-tenant existence disclosure).
- `409`: requested revision is stale for a mutation; this read contract itself is snapshot-consistent.
- `503`: required order/session source is unavailable. Do not substitute zeros.

All timestamps must include an offset and identify the venue timezone in response metadata. The server derives venue scope from the authenticated principal and its authorized venue membership.

## Required focused tests before implementation is exposed

- cross-venue table/session/order IDs never leak;
- unlinked orders and orders linked to a prior seating session are excluded;
- concurrent seating/session changes cannot produce duplicate active sessions or mixed-revision totals;
- quantities must be positive integers; prices and totals remain integer cents;
- voided lines are excluded, historical snapshots remain stable after menu edits;
- empty is zero, unavailable is not zero;
- guest count cannot exceed physical inventory capacity.

## Deferred dependencies

The current inspected develop snapshot confirms the operational-statistics Python module and its tests, but this run did not verify a table/session/order persistence module, authenticated HTTP route, or executable test environment. Implement this read model only after those source boundaries are located and their authorization and transaction semantics are verified. No public endpoint, real data, payment integration or deployment is authorized by this specification.
