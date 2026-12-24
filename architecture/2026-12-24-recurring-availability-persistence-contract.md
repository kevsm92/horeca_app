# 2026-12-24 — Recurring weekly availability persistence contract

## Increment selected
The 21 December recurring-preference domain and 22 December roster-preview boundary exist, but the inspected develop tree has no recurring-preference persistence adapter. The one-off availability request store is not a substitute: its lifecycle and event schema are distinct. This milestone records the concrete persistence contract needed to make employee-declared weekly preferences durable without treating them as shifts or attendance.

## SQLite schema

```sql
CREATE TABLE staff_weekly_availability_preference (
  venue_id TEXT NOT NULL,
  preference_id TEXT NOT NULL,
  employee_id TEXT NOT NULL,
  weekday INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),
  local_start TEXT NOT NULL,
  local_end TEXT NOT NULL,
  timezone_name TEXT NOT NULL,
  starts_on TEXT NOT NULL,
  ends_on TEXT,
  label TEXT NOT NULL CHECK (length(label) <= 80),
  status TEXT NOT NULL CHECK (status IN ('active', 'revoked')),
  revision INTEGER NOT NULL CHECK (revision >= 1),
  created_at_utc TEXT NOT NULL,
  updated_at_utc TEXT NOT NULL,
  PRIMARY KEY (venue_id, preference_id),
  CHECK (local_end > local_start),
  CHECK (ends_on IS NULL OR ends_on >= starts_on)
);

CREATE INDEX idx_weekly_preference_employee
  ON staff_weekly_availability_preference
     (venue_id, employee_id, status, weekday);

CREATE TABLE staff_weekly_availability_audit (
  event_id TEXT PRIMARY KEY,
  venue_id TEXT NOT NULL,
  preference_id TEXT NOT NULL,
  employee_id TEXT NOT NULL,
  actor_id TEXT NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('created', 'revised', 'revoked')),
  previous_revision INTEGER,
  revision INTEGER NOT NULL CHECK (revision >= 1),
  recorded_at_utc TEXT NOT NULL,
  FOREIGN KEY (venue_id, preference_id)
    REFERENCES staff_weekly_availability_preference (venue_id, preference_id)
);
```

Add database triggers that reject UPDATE and DELETE on the audit table. The migration must be idempotent and tested against the repository's existing SQLite connection conventions before integration.

## Transaction contract

1. The authenticated service resolves venue, employee and actor IDs from the trusted principal. Never accept these authority fields from the request body. Confirm active membership before storage access.
2. Creation validates the already-defined domain output, then uses BEGIN IMMEDIATE to insert the preference at revision 1 and its created audit event in one transaction. A failure in either insert rolls back both.
3. Edit/revocation uses BEGIN IMMEDIATE and reads by the compound venue/preference/employee key. Require active status and exact expected revision; update only mutable fields with a revision predicate; append the corresponding audit event before commit.
4. Only local interval, effective dates, neutral label and active/revoked status are mutable. Employee, venue, weekday and IANA timezone are immutable in this first persistence slice. A timezone/weekday change requires a new preference ID, preserving provenance.
5. Exact event replay returns an idempotent no-op only when every stored audit field matches. Reuse of an event ID with different actor, scope, action, revision or timestamp is a hard conflict.
6. Rejected stale revisions, cross-venue IDs, duplicate IDs and audit-write failures must leave both preference and audit tables unchanged.
7. Revocation is terminal; historical rows remain available for provenance, but revoked preferences are excluded from roster previews.

## Required focused tests before merge

- Create writes preference and audit atomically.
- Exact create replay is idempotent; altered-payload event-ID collision fails.
- Duplicate preference ID in the same venue fails without an orphan audit row.
- Forced audit insert failure rolls back the preference write.
- Valid revision increments exactly once and appends an audit event.
- Stale revision and wrong venue/employee scope fail without mutation.
- Concurrent updates using the same expected revision permit at most one winner.
- Revocation is audited, remains queryable, and cannot be revised again.
- Audit UPDATE and DELETE are rejected by the database.
- Preview reads ignore revoked and out-of-effective-range preferences and preserve source revision provenance.

## Boundaries and next dependency

This adapter must remain domain/storage-only; do not add a public route in this increment. The roster preview remains advisory: a clear preference match is not proof of availability, and a conflict is not an automatic publication block or disciplinary signal. Do not collect reasons, diagnoses or health information. No employee notifications, payroll actions, mobile punches, or external integrations.

**Verification status:** source inspection confirmed the domain creator, revision helper and preview adapter are present, while no persistence adapter was found at the checked paths. This document is a technical specification only; no code or test execution is claimed. Next implementation should add the migration, atomic store and the focused tests above, then inspect the GitHub Actions result on develop.