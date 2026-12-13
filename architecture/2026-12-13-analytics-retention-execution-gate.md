# Analytics retention execution gate — 2026-12-13

## Scope of this increment

Define the next safe implementation boundary for applying the existing venue-configured retention schedule to manager analytics query-ledger metadata. The current `backend/retention_schedule.py` validates explicit rules only; it does not delete records. The query-ledger schema remains a design document, not an active migration.

## Required execution contract

1. Retention evaluation is a dry-run by default and returns counts by venue and data category, the rule/version used, evaluation timestamp, and the proposed cutoff. It must not return actor identifiers or row contents to ordinary managers.
2. A destructive run requires a separately authenticated privacy/security service principal, explicit approved schedule version, and an auditable execution request. A manager dashboard role is insufficient.
3. Compute eligibility from the approved category rule and a trusted server timestamp. Never accept a client-supplied cutoff, venue scope, or retention duration.
4. Legal hold, unresolved investigation, export preservation requirement, or missing/ambiguous schedule makes a record ineligible for deletion. Fail closed if hold state cannot be checked.
5. Delete only expired query-decision metadata, never raw attendance, roster, absence, wage, SOP evidence, or export artifacts through this analytics-specific job.
6. Evaluate and delete within one venue-scoped transaction; concurrent runs must be serialized/idempotent. Do not delete rows newer than the approved cutoff.
7. Emit an append-only deletion audit event containing execution ID, venue, category, rule/version, cutoff, count, actor/service identity and completion timestamp. Do not copy deleted row contents into the audit.
8. If deletion or audit persistence fails, roll back the transaction. No partial success may be reported.
9. Keep a configurable retention schedule with purpose, owner and venue-specific legal-review reference. No universal legal retention duration is asserted here.

## Focused acceptance tests for the later implementation

- Dry-run produces a deterministic eligible count and performs zero writes.
- Missing rule, expired approval, missing hold-state source, and unknown category fail closed.
- Legal-held and not-yet-expired rows remain untouched.
- Venue A execution cannot affect Venue B.
- Two concurrent executions cannot double-count or partially delete.
- A forced audit-write failure rolls back deletion.
- Only query-ledger metadata is in scope; employee-level source tables remain unchanged.
- Repeating a completed execution is idempotent and does not create misleading duplicate audit events.

## Dependencies and release boundary

Before implementation, inspect the actual SQLite migration/connection conventions and implement the query-ledger migration and transaction service together. The canonical period policy PR (#6) is still open and must be reviewed/CI-verified; this document does not duplicate its helper. Authenticated service identity, venue isolation, transaction-level tests, and approved venue retention/legal review are prerequisites. No public endpoint, real staff data, automatic legal-compliance claim, external service, or deployment is introduced.

## Current status

Architecture-only increment. No deletion code or migration was added, no tests were executed in this run, and the existing schedule validator remains configuration-only.
