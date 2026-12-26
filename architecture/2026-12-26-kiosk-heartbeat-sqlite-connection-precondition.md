# 2026-12-26 — Kiosk heartbeat SQLite connection precondition

**Scope:** implementation note discovered while preparing the heartbeat store. This is not a heartbeat implementation or a claim that repository tests ran.

## Verified source dependency

The current `backend/kiosk_device_registry.py` creates the kiosk registry schema and uses explicit `BEGIN IMMEDIATE` inside its write operations. Its initializer executes DDL on the caller's connection. The heartbeat persistence design also requires `BEGIN IMMEDIATE` so registry revalidation, sequence comparison, receipt append and latest-state upsert are serialized.

## Required connection lifecycle

1. The application/store factory owns connection creation and enables `PRAGMA foreign_keys=ON`.
2. Run `init_kiosk_device_schema` and `init_kiosk_heartbeat_schema` during migration/bootstrap, then commit that bootstrap transaction before accepting commands.
3. A heartbeat command requires an idle connection (`db.in_transaction is False`). It must not silently commit a caller's unrelated work or nest a transaction.
4. The command starts exactly one `BEGIN IMMEDIATE`, re-reads the registry row (venue, enabled flag and credential generation), performs idempotency checks, writes receipt + latest state, then commits.
5. Every exception rolls back the command transaction. If a caller has an open transaction, fail clearly before issuing SQL and leave that transaction untouched.

## Focused regression cases

- Bootstrap schema creation followed by explicit commit permits a heartbeat write.
- Calling the command while the connection already has a transaction fails with a clear precondition error and does not commit or roll back caller work.
- Two independent connections racing the same next sequence serialize: same payload becomes accepted then duplicate; a different payload at the same sequence conflicts.
- A failure between receipt insert and latest-state upsert rolls back both writes.
- Revocation/credential rotation committed before the heartbeat's registry re-read rejects the stale principal.
- Foreign-key enforcement remains enabled on every production connection, not just the migration connection.

## Verification boundary and next step

The remote Python module was inspected, but this run did not have a checked-out repository/test environment. A temporary isolated test harness exposed that SQLite raises `cannot start a transaction within a transaction` if setup writes have not been committed; the harness also had two test-fixture errors, so **no passing test result is claimed**. Before implementation, fix the fixture lifecycle and add an explicit idle-connection guard to the store. Do not work around the error by committing caller-owned transactions.

No HTTP endpoint, attendance write, employee identifier, external device, real telemetry or public deployment is introduced. Synthetic-only; €0 additional spend.
