# Table seating concurrency guard

**Status:** design increment; implementation and runtime verification pending  
**Scope:** prevent double seating and over-capacity assignment in one venue.  
**Data:** synthetic only. No HTTP exposure or production data.

## Invariants

1. A physical table belongs to exactly one venue. Every seating operation resolves the venue from the authenticated server-side principal; a client-supplied venue identifier is never authoritative.
2. A table may have at most one active seating session. "Active" is a domain state, not inferred from a non-null guest count.
3. The sum of active seated guests assigned to a table must not exceed its physical seat capacity. Visual floor-plan dimensions are presentation metadata and never change capacity.
4. A seating assignment, its capacity check, and its audit event commit atomically.
5. A retry with the same operation idempotency key returns the original result; a different concurrent request must re-evaluate current state.
6. A failed or conflicting attempt leaves no partial assignment or audit record that claims success.

## SQLite transaction protocol

Use a write transaction (`BEGIN IMMEDIATE`) before reading mutable table/session state. Resolve the table by both its stable ID and server-derived venue ID. Re-read active occupancy inside the transaction, validate the requested guest count as a positive integer, and compare the resulting occupancy with the persisted physical seat capacity. Insert/update the seating session and append its audit event in the same transaction. Commit only after all checks succeed; rollback on any exception.

Do not rely on an application-level "check then write" outside the transaction: two workers can both observe an empty table and race to seat it.

## Database constraints

Where the schema permits, enforce one active session per physical table with a partial unique index on the table foreign key for rows whose lifecycle state is active. Ensure the table foreign key includes venue ownership (composite key or equivalent guarded relationship), so a session cannot reference another venue's table. Keep capacity validation in the same serialized transaction; a simple unique index cannot enforce a sum-of-guests constraint.

Illustrative SQLite index (adapt names and active-state representation to the verified schema before migration):

```sql
CREATE UNIQUE INDEX IF NOT EXISTS uq_one_active_session_per_table
ON seating_sessions(table_id)
WHERE status = 'active';
```

This index is not sufficient by itself: venue ownership, guest-count capacity, idempotency, and audit atomicity remain mandatory.

## Focused regression matrix

| Case | Expected result |
|---|---|
| Two concurrent requests seat the same table | Exactly one active session; loser receives a conflict |
| Two requests compete for the last available seats | At most one succeeds if both would exceed capacity |
| Request references another venue's table | Not found/forbidden without revealing cross-venue data |
| Guest count is zero, negative, fractional, or non-numeric | Validation failure; no writes |
| Retry repeats the same idempotency key and payload | Original outcome returned; no duplicate session/audit |
| Retry reuses key with a different payload | Conflict |
| Transaction fails after session write but before audit append | Entire transaction rolls back |
| Table visual dimensions are changed | Physical capacity and active occupancy are unchanged |
| Capacity reduction is below active occupancy | Rejected; existing seated guests remain valid |

## Integration gates

- Apply the protocol to the actual verified table/session repository and transaction boundary; do not copy the illustrative SQL blindly.
- Add deterministic two-connection concurrency tests against the same SQLite database (not separate in-memory databases).
- Assert database state and audit rows after both successful and rejected operations.
- Run the existing table, API, tenant-isolation, and full focused test suites before enabling the flow.
- Keep the route offline until authentication, CSRF, venue authorization, and secret hygiene are independently verified.

## Current limitation and next dependency

The accessible `develop` README confirms an operational KPI slice but does not expose table/session implementation details. Repository code search returned no matching table/seating files, so no migration or runtime code was safely inferred or changed in this increment. The next implementation step is to inspect the actual table/session module and map these invariants to its schema and transaction API, then add the concurrency tests above.