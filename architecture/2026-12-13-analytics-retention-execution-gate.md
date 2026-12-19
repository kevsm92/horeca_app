# Analytics retention execution gate — 2026-12-13

## Scope of this increment

Reconcile the retention boundary with the current develop implementation. Inspection confirms that `backend/workforce_query_ledger.py` already creates the SQLite query-decision table and indexes at runtime, and `tests/test_workforce_query_ledger.py` covers canonical periods, duplicate-query denial, venue/actor separation, daily budget, timestamp validation, and deliberate non-deletion of expired rows. The earlier 2026-12-07 schema note is therefore historical: the ledger is implemented, although it is not a standalone migration.

The separate `backend/retention_schedule.py` only validates explicit venue-configured rules. It does not authorize or execute deletion. No retention executor is present in the inspected paths.

## Required execution contract

1. Retention evaluation is dry-run by default and returns counts by venue and data category, policy version, evaluation timestamp and proposed cutoff. It must not return actor identifiers or row contents to ordinary managers.
2. Destructive execution requires a separately authenticated privacy/security service principal, an explicitly approved schedule version and an auditable execution request. A manager dashboard role is insufficient.
3. Derive venue, cutoff and retention duration from trusted server context and the approved schedule. Never accept client-supplied values for these fields.
4. Legal hold, unresolved investigation, export-preservation requirement, or missing/ambiguous schedule makes a record ineligible. Fail closed if hold state cannot be checked.
5. Scope this first job only to expired rows in `workforce_analytics_query_ledger`. Never delete raw attendance, roster, absence, wage, SOP evidence or export artifacts through this analytics-specific job.
6. Evaluate and delete within one venue-scoped transaction; serialize concurrent runs and make retries idempotent.
7. Emit an append-only deletion audit event containing execution ID, venue, category, rule/version, cutoff, count, service identity and completion timestamp. Do not copy deleted row contents into the audit.
8. If deletion or audit persistence fails, roll back the transaction. No partial success may be reported.
9. Keep retention duration configurable and tied to purpose, owner and venue-specific legal-review reference. No universal legal retention duration is asserted.

## Focused acceptance tests for the executor

- Dry-run produces a deterministic eligible count and performs zero writes.
- Missing rule, expired approval, missing hold-state source and unknown category fail closed.
- Held and not-yet-expired rows remain untouched.
- Venue A execution cannot affect Venue B.
- Two concurrent executions cannot partially delete or double-report.
- Forced audit-write failure rolls back deletion.
- Only query-ledger metadata is in scope; source workforce tables remain unchanged.
- Repeating a completed execution is idempotent and does not create misleading duplicate audit events.
- The existing dashboard query path continues to retain expired metadata until this separately authorized executor runs.

## Dependencies and release boundary

Before implementation, inspect the repository's actual SQLite connection conventions and migration runner, the current canonical-period policy review/CI state, and any approved retention schedule source. The runtime-created ledger must be reconciled with migration ownership before adding a second schema authority. A trusted service identity, venue isolation, hold-state source, append-only audit storage and transaction-level tests are mandatory prerequisites.

No public endpoint, real staff data, automatic legal-compliance claim, external service or deployment is introduced. This document does not approve any numeric retention period.

## Current status

Documentation-only reconciliation. No deletion code, migration or schema change was added, and no tests were run for this documentation increment. Existing query-ledger tests remain the verified implementation evidence; retention execution remains unimplemented and blocked on the prerequisites above.
