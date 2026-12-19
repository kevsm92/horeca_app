# Tables hardening — regression contract

Status: specification only; executable table implementation and test runner were not reachable during this increment. This document is not evidence that the safeguards already exist.

## Scope

Harden physical-table seating and table-to-order linkage. A visual floor-plan object is never a capacity source of truth: physical table inventory and its seat count are authoritative.

## Required invariants

1. **Venue ownership:** every table, seating session, reservation, and linked order is scoped to the authenticated venue resolved by the server. Ignore or reject client-supplied venue identifiers. Cross-venue reads and writes fail closed.
2. **Single active seating:** at most one active seating session may occupy a physical table at a time. Enforce this in the persistence transaction (unique/partial constraint where supported), not only in UI validation.
3. **Capacity:** a seating assignment must reference an existing, active physical table and guest count must be a positive integer no greater than that table's physical seat capacity.
4. **No destructive resize:** changes to physical capacity cannot reduce it below the active seated guest count. Visual width/height changes are separate presentation metadata and cannot change physical capacity.
5. **Atomic assignment:** checking availability and creating the seating session happen in one transaction. A losing concurrent request receives a conflict response and creates no partial session or order link.
6. **Order linkage:** an order may be linked only to a valid active seating session in the same venue. A stale/closed session cannot receive new items.
7. **Money integrity:** displayed running totals derive from persisted integer-cent line amounts and quantities; no floating-point currency arithmetic.
8. **Auditability:** record actor, venue, operation, timestamp and before/after revision for manager changes. Do not silently overwrite conflicting revisions.

## Minimum focused regression cases

| Case | Expected result |
|---|---|
| Seat valid party at available table | One active session created |
| Seat party above physical capacity | Validation failure; no write |
| Seat same table twice sequentially | Second attempt conflicts |
| Two concurrent requests for last available table | Exactly one succeeds |
| Attempt assignment using another venue's table ID | Not found/forbidden; no data leak |
| Reduce physical capacity below seated guests | Rejected |
| Change visual dimensions only | Physical capacity unchanged |
| Link order to active same-venue session | Accepted |
| Link order to closed or foreign session | Rejected |
| Update stale floor-plan revision | Conflict; no lost update |
| Sum quantities and integer-cent prices | Exact deterministic total |

## Transaction and concurrency test shape

Run two independent database connections against the same table. Synchronize both callers immediately before the transactional availability check, then attempt assignment. Assert one success, one conflict, one active session, and no orphan rows. Repeat against the production database engine before release; an in-memory SQLite-only pass is not sufficient evidence for another engine's locking semantics.

## Release gates

- Authenticated manager authorization and server-derived venue context are verified.
- Database constraints and transaction rollback are exercised, including concurrent writers.
- Floor-plan keyboard operation and non-colour occupancy labels remain accessible.
- Existing table, reservation, order and menu tests pass.
- No production data, live payments, customer communications or deployment are involved.

Until these gates are implemented and executed, keep table APIs private/offline.