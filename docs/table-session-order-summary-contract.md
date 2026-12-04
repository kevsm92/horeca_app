# Table / seating-session order summary contract

Status: design contract only; no executable table or order domain was present in the inspected repository snapshot on 2026-12-04. This document defines the next bounded implementation seam. It does not claim that table APIs, authenticated routes, or order persistence exist.

## Scope

A table detail view may show orders only when an order is explicitly linked to the same venue's active seating session. A table's current occupancy is not evidence that an order belongs to it. Do not infer a link from timestamps, table labels, guest names, or proximity.

## Read model

A future authenticated, venue-scoped read should return:
- table_id, table_label, physical_capacity, and occupancy_status;
- seating_session_id, session_status, seated_guest_count, and server-recorded start time;
- zero or more linked order summaries, each with stable order_id, status, and currency;
- order lines with stable line ID, product snapshot/name, integer quantity, unit price in integer euro cents, and line total in integer euro cents;
- order subtotal and running total in integer euro cents, plus an explicit indication of whether tax/service/tip are included.

No floating-point money. The server computes totals from immutable order-line price snapshots; clients must not submit or override totals. EUR is explicit, not inferred from locale.

## Integrity rules

1. Every table, session, order, and line is resolved under the authenticated principal's server-derived venue. Reject cross-venue identifiers without revealing whether they exist.
2. An order can be linked only to one valid seating session at a time. Link/unlink operations require an authorized role and an auditable reason.
3. A session must reference a physical table belonging to the same venue. The seated guest count must be a non-negative integer and no greater than the table's physical seat capacity.
4. A table cannot have two active seating sessions. Session creation and assignment must be one transaction with a uniqueness/locking strategy; a read-then-write check alone is race-prone.
5. Closing or moving a session must not silently reassign its orders. Require an explicit, authorized transfer operation and preserve the original link in audit history.
6. If order source data is unavailable, return an explicit unavailable state; never fabricate zero orders or a zero running total. An actual empty list is distinct from unavailable data.
7. Do not expose customer personal data in this summary. Use operational identifiers and aggregate guest count only.

## Suggested response semantics

- orders: [] means the linked session was successfully read and has no linked orders.
- orders_status: unavailable means the source could not be read; monetary totals must be null, not zero.
- orders_status: available permits integer-cent totals and line items.
- Conflict responses should identify a stale revision or active-session conflict without leaking another venue's records.

## Focused acceptance tests required before implementation is exposed

- A valid linked order displays correct quantity, unit price, line total, and aggregate in integer cents.
- Empty orders and unavailable order source are distinguishable.
- A table with no active session returns no order details.
- A foreign-venue table/session/order ID is rejected under the authenticated venue context.
- Two concurrent attempts to seat the same table produce exactly one active session.
- A guest count above physical capacity is rejected; a capacity edit below active seated guests is rejected.
- Moving/closing a session does not silently move its orders; explicit transfer records actor, time, reason, and prior/new session.
- Client-supplied totals are ignored or rejected.
- Responses contain no guest names, contact details, payment credentials, or staff HR data.

## Dependencies / release gates

Implementation depends on verified venue authentication and authorization, physical table inventory, seating-session persistence with transactional conflict protection, and a trusted order/line source. The repository currently documents the operational KPI slice as framework-neutral and non-public; this contract does not create an HTTP endpoint or bypass that boundary. Keep all examples synthetic. No payment processor, real transaction, external communication, deployment, or paid service is involved.

## Backlog

1. Recover/verify the actual table and order source modules and tests on develop.
2. Implement the read-only session summary projection behind existing authenticated venue context.
3. Add focused tests above, including transactional concurrency and integer-cent arithmetic.
4. Add the authorized explicit order-to-session link/transfer command with append-only audit provenance.
5. Integrate the React table detail consumer only after the Python contract is verified; do not duplicate the separate frontend styling work.