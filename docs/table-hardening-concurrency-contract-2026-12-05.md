# Table hardening — concurrency and seating invariants

**Status:** implementation/verification contract; not evidence that the current application enforces these rules.  
**Date:** 2026-12-05  
**Scope:** one bounded hardening increment: define the atomic seating boundary and its minimum regression cases. No production data, live service, or external integration.

## Required invariants

1. **Venue ownership is server-derived.** A caller cannot select or override the venue used for table, seating-session, reservation, or order lookup. Every referenced row must belong to that venue.
2. **Physical capacity is authoritative.** A table's usable capacity comes from its physical seat inventory, not its visual floor-plan dimensions. A seating request with guest count less than 1 or greater than available seats is rejected.
3. **Single active seating per physical table.** At most one non-closed seating session may occupy a physical table at a time. A stale client view must not permit a second assignment.
4. **Atomic assignment.** Validate table ownership, active occupancy, capacity, and session state and create the assignment in one database transaction. Enforce the single-active-session invariant with a database constraint where the storage model permits; application-only preflight checks are insufficient under concurrency.
5. **Optimistic revisions.** Mutations that edit a table or seating session must carry the revision observed by the client. A stale revision fails with a conflict and must not overwrite newer state.
6. **No destructive capacity reduction.** Physical seat inventory cannot be reduced below the maximum guest count of any active seating session. Visual width/height changes are independent and cannot change physical capacity.
7. **Idempotent close/retry behavior.** Repeating a close request must not create duplicate closure events or reopen/reassign a table. Retried assignment requests must not create duplicate sessions.
8. **Order linkage is scoped.** Orders/items shown for a table must be linked through the same venue-owned active seating session; totals use integer minor units and must not be inferred from unrelated orders.

## Minimum automated regression matrix

| Case | Setup / action | Expected result |
|---|---|---|
| Concurrent seat | Two independent transactions attempt to seat the same table | Exactly one succeeds; the other receives a conflict |
| Capacity boundary | Seat exactly the physical seat count | Accepted |
| Over capacity | Seat one guest above physical capacity | Rejected; no session persisted |
| Invalid count | Zero or negative guests | Rejected |
| Cross-venue reference | Venue A attempts to assign Venue B table/session | Not found or forbidden; no data disclosed |
| Stale revision | Update using an older revision | Conflict; persisted state unchanged |
| Capacity reduction | Reduce seats below active guest count | Rejected |
| Visual resize | Change visual dimensions only | Physical seat count and occupancy unchanged |
| Close retry | Close the same active session twice | One closure transition; table remains available once |
| Duplicate request | Retry same idempotency key | Same logical result; one session only |
| Order isolation | Query table items through another venue/session | No foreign items or totals returned |
| Rollback | Force failure after validation but before commit | No partial assignment or orphan session |

## Transaction strategy

- Use a transaction with a write lock/serializable equivalent for the assignment path; confirm the selected database's actual isolation semantics before relying on them.
- Backstop the invariant with a uniqueness constraint over the table's active-session representation (for example, a partial unique index on open sessions if supported). If the schema uses a current-session pointer, update it conditionally and atomically.
- Return a stable conflict response for races and stale revisions. Do not retry a losing assignment invisibly.
- Keep audit events append-only and write them in the same transaction as the state transition.
- Do not use a client-supplied venue ID as an authorization boundary.

## Verification gate before enabling table writes

Inspect the actual schema and route implementation; implement the constraints and tests above against the repository's real persistence layer; run the focused concurrency tests against the same database engine/configuration used by the application; then run the relevant regression suite. Until that is done, table assignment/write paths must remain local/mock-only and must not be exposed publicly.

## Explicit non-goals

No changes to table UI, floor-plan styling, reservations, payment processing, QR ordering, staff attendance, or deployment. No assertion of legal certification or production readiness.
