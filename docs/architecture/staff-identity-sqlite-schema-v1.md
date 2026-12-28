# Staff identity and venue-scoped role-grant schema v1

**Milestone:** 2026-12-28 — relational persistence contract for the staff identity lifecycle.
**Status:** implementation-ready schema specification; not an applied migration.
**Scope:** fictional-data foundation only. This document does not establish that authentication, an HTTP API, a SQLite migration runner, or session revocation is implemented.

## Boundary and integration assumptions

- Main HORECA owns staff employment episodes and roster references. HORECA Time remains a separate attendance authority; do not copy punch records into these tables.
- `business_id`, `venue_id`, `person_ref_id`, and `actor_ref_id` are opaque server-owned identifiers. Map them to the repository's verified tenant/venue/person tables when those are inspected. Do not invent a parallel tenant table or accept client-supplied scope as authority.
- Credentials, password hashes, PINs, invitation bearer tokens, medical/absence details, payroll data and personal contact details are deliberately absent.
- All timestamps are UTC RFC 3339 strings at the persistence boundary. Convert to venue-local time only for display and schedule rules.
- Foreign keys must be enabled on every SQLite connection. Apply schema changes transactionally and verify the actual SQLite version before relying on optional features.

## Proposed SQLite migration

The migration must be adapted to verified existing table names and ID types before application. It is intentionally additive and does not cascade-delete employment history.

```sql
CREATE TABLE staff_employment_episodes (
    id TEXT PRIMARY KEY,
    business_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    person_ref_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('INVITED', 'ACTIVE', 'SUSPENDED', 'OFFBOARDED')
    ),
    started_at_utc TEXT,
    ended_at_utc TEXT,
    created_at_utc TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL,
    created_by_actor_ref TEXT NOT NULL,
    UNIQUE (business_id, venue_id, id),
    CHECK (ended_at_utc IS NULL OR started_at_utc IS NULL
           OR ended_at_utc >= started_at_utc)
);

CREATE INDEX idx_staff_episode_venue_status
    ON staff_employment_episodes(business_id, venue_id, status);

CREATE INDEX idx_staff_episode_person
    ON staff_employment_episodes(business_id, person_ref_id);

CREATE TABLE staff_role_grants (
    id TEXT PRIMARY KEY,
    business_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    employment_episode_id TEXT NOT NULL,
    capability TEXT NOT NULL CHECK (length(trim(capability)) > 0),
    effective_from_utc TEXT NOT NULL,
    effective_until_utc TEXT,
    granted_by_actor_ref TEXT NOT NULL,
    granted_at_utc TEXT NOT NULL,
    revoked_by_actor_ref TEXT,
    revoked_at_utc TEXT,
    revocation_reason_code TEXT,
    FOREIGN KEY (business_id, venue_id, employment_episode_id)
      REFERENCES staff_employment_episodes(business_id, venue_id, id)
      ON DELETE RESTRICT,
    CHECK (effective_until_utc IS NULL
           OR effective_until_utc > effective_from_utc),
    CHECK (
      (revoked_at_utc IS NULL AND revoked_by_actor_ref IS NULL
       AND revocation_reason_code IS NULL)
      OR
      (revoked_at_utc IS NOT NULL AND revoked_by_actor_ref IS NOT NULL
       AND revocation_reason_code IS NOT NULL
       AND length(trim(revocation_reason_code)) > 0)
    ),
    UNIQUE (business_id, venue_id, employment_episode_id,
            capability, effective_from_utc)
);

CREATE INDEX idx_staff_grant_authorization
    ON staff_role_grants(
      business_id, venue_id, employment_episode_id,
      capability, effective_from_utc, effective_until_utc, revoked_at_utc
    );

CREATE TABLE staff_identity_audit_events (
    id TEXT PRIMARY KEY,
    business_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    employment_episode_id TEXT NOT NULL,
    actor_ref_id TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK (event_type IN (
      'EPISODE_CREATED', 'ACTIVATED', 'SUSPENDED', 'REINSTATED',
      'OFFBOARDED', 'ROLE_GRANTED', 'ROLE_REVOKED'
    )),
    occurred_at_utc TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    prior_status TEXT,
    new_status TEXT,
    role_grant_id TEXT,
    correlation_id TEXT NOT NULL,
    FOREIGN KEY (business_id, venue_id, employment_episode_id)
      REFERENCES staff_employment_episodes(business_id, venue_id, id)
      ON DELETE RESTRICT,
    FOREIGN KEY (role_grant_id) REFERENCES staff_role_grants(id)
      ON DELETE RESTRICT
);

CREATE INDEX idx_staff_audit_episode_time
    ON staff_identity_audit_events(
      business_id, venue_id, employment_episode_id, occurred_at_utc, id
    );

CREATE TRIGGER staff_identity_audit_no_update
BEFORE UPDATE ON staff_identity_audit_events
BEGIN
  SELECT RAISE(ABORT, 'staff identity audit events are append-only');
END;

CREATE TRIGGER staff_identity_audit_no_delete
BEFORE DELETE ON staff_identity_audit_events
BEGIN
  SELECT RAISE(ABORT, 'staff identity audit events are append-only');
END;
```

## Transaction and authorization invariants

1. Resolve the authenticated principal, business, venue and capability on the server for every operation. A request body or query parameter cannot select another venue.
2. Default deny. A grant is active only when its employment episode is ACTIVE, its venue matches the resolved principal, its capability matches exactly, its effective interval contains the server's current UTC time, and it has not been revoked.
3. Create an employment episode and its `EPISODE_CREATED` audit event in one transaction. Every lifecycle transition updates the current projection and appends exactly one corresponding audit event atomically.
4. Suspension and offboarding revoke active grants and invalidate sessions/capability caches in the same logical operation. If session revocation cannot be confirmed, fail closed. The actual session store is a separate dependency and is not specified as implemented here.
5. Offboarding preserves the episode, grant history, roster references and attendance references. Do not cascade-delete historical records. A rehire creates a new episode; do not reactivate old credentials or rewrite the previous episode.
6. Grant creation requires an active episode and an actor currently authorized to grant that exact capability. Manager, HR-sensitive, payroll, inspector and kiosk-administration capabilities must each require explicit privileged policy; ordinary onboarding never grants them.
7. Prevent duplicate active grants and overlapping effective intervals for the same episode/capability in the service transaction. SQLite has no portable exclusion constraint for interval overlap; serialize writes with a transaction (for example `BEGIN IMMEDIATE`), query for overlap, then insert. A unique key alone is insufficient.
8. Audit events record opaque actor/target references, reason codes and server timestamps only. Never put secrets, invitation tokens, diagnoses, payroll amounts or unnecessary personal data in audit metadata.

## Required focused tests before migration activation

- Composite tenant/venue foreign key rejects a grant attached to an episode in another venue.
- Cross-venue and missing-venue authorization both deny; client-supplied venue values do not change the resolved scope.
- Future, expired, revoked and wrong-capability grants deny; an active matching grant allows only the intended capability.
- SUSPENDED and OFFBOARDED episodes deny access even if a stale grant row remains.
- Grant intervals with end <= start reject; overlapping grants are rejected under concurrent writer transactions.
- Two concurrent offboarding attempts produce one lifecycle transition/audit event; retries are idempotent.
- Audit UPDATE and DELETE fail; a failed audit insert rolls back the lifecycle/grant mutation.
- Offboarding retains history and prevents new grants; rehire creates a distinct episode.
- Session revocation failure prevents success from being reported and blocks subsequent access.
- Ordinary staff onboarding cannot grant manager, HR, payroll, inspector or kiosk-administration capabilities.
- Schema migration rollback leaves the pre-migration database intact; foreign-key checks pass after migration.

## Activation gate and next dependency

This is a schema contract only. Before applying it, inspect the latest `develop` tree for the actual Python SQLite persistence layer, tenant/venue tables, migration conventions, authentication principal and test harness. Then implement the migration and transaction/service tests against those real components. Do not expose routes or onboard real staff until authentication, CSRF/origin protection, server-derived venue context, RBAC, session revocation and negative tests are verified.

## Privacy and legal review notes

The Belgian Data Protection Authority states that employee schedules and attendance-related records are personal data, and that personnel-file access must be limited to authorized persons and purpose. Employee transparency, access/correction rights, security and purpose-based retention therefore remain product requirements. The schema deliberately omits diagnosis and detailed HR/pay data. This specification is not legal advice and does not settle sector CBA/CAO, work-regulation, retention or working-time requirements for a particular venue.
