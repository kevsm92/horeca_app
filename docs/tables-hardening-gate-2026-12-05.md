# Tables hardening gate — 2026-12-05

Status: **design increment only; executable implementation not verified**.

## Repository inspection

The reachable `develop` branch contains a README that describes the HORECA repository as an initialization baseline and identifies a framework-neutral `horeca_ops` KPI slice. The inspected paths `backend/app.py`, `backend/main.py`, `backend/api.py`, and `backend/tests/test_roster.py` do not exist on `develop`. The available repository search did not surface table-domain source or tests. No source archive was assumed to be current or trusted.

This document therefore records a concrete hardening gate without claiming that table code, migrations, or tests were implemented. Do not infer the reported earlier roster increment from the issue text to be present in this branch.

## Required invariants before enabling table writes

1. **Venue ownership:** every physical table, seating session, assignment, floor-plan revision, and order-to-session link belongs to one venue. Resolve venue from authenticated server-side identity/context; never accept a client-selected venue as authority.
2. **Physical capacity:** a table's seat capacity is an inventory fact. Visual width/height and floor-plan coordinates are presentation metadata and cannot change physical capacity.
3. **No over-seating:** active seated guest count must be less than or equal to physical seat capacity. Reject reductions below active occupancy; do not silently evict guests.
4. **Single active assignment:** a physical table may have at most one active seating session at a time. Enforce in the persistence layer, not only in UI preflight.
5. **Atomic seating:** validate venue ownership, table state, capacity, and session state and create the assignment in one transaction. Two concurrent requests for the same table must yield exactly one success.
6. **Revision-aware edits:** floor-plan and table metadata mutations carry an expected revision. Stale writes fail with a conflict and do not overwrite newer coordinates or inventory facts.
7. **Safe order association:** only verified orders from the same venue may be linked to the active seating session. Monetary totals use integer EUR cents; quantities and line ownership are validated server-side.
8. **Auditable transitions:** record actor, venue, operation, timestamp, and before/after revision for seating, unseating, and capacity-affecting changes. No backdated or silent state repair.

## Focused regression matrix

| Case | Expected result |
|---|---|
| Venue A attempts to read or seat Venue B table | Deny; no state change |
| Seat count exceeds physical capacity | Reject atomically |
| Capacity reduction below active seated guests | Reject; existing session unchanged |
| Two concurrent seat requests for one table | One commit; one conflict |
| Retry same request after timeout with same idempotency key | Return original outcome; no duplicate session |
| Seat table already occupied | Conflict; preserve current session |
| Stale floor-plan revision | Conflict; preserve latest coordinates |
| Change visual dimensions | Physical seat capacity remains unchanged |
| Link order from another venue | Deny; no association |
| Unseat then seat a new session | Allowed only after prior session is terminal |
| Transaction fails midway | Full rollback; no partial assignment or audit gap |

## Implementation sequence

1. Inspect and restore the actual table domain/schema and existing test conventions from the current `develop` tree.
2. Add database-level uniqueness for one active session per physical table (using a partial unique index where supported, or an equivalent transactionally enforced representation).
3. Add a transaction-scoped seat command with server-derived venue scope, capacity validation, and idempotency.
4. Add revision checks for floor-plan/table updates.
5. Add the matrix above as focused automated tests, including a real two-connection concurrency test against the chosen SQLite transaction mode.
6. Verify all existing table, reservation, menu, and roster tests before considering a PR to `main`.

## Explicit non-goals and safety

No production data, public endpoint, payment processor, customer communication, supplier order, external service, or deployment is involved. Keep all fixtures fictional. This document is an internal engineering gate, **not** an operational food-safety certificate or a claim that table hardening is complete.

## Next dependency

The next implementation run requires the actual table source/schema and test suite to be reachable on `develop`. If absent, recover them through reviewed commits/PRs rather than guessing file contents or replacing unrelated repository history.
