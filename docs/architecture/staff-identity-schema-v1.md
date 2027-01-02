# Staff identity persistence slice — SQLite schema proposal v1

Status: implementation-ready design; not yet executable repository migration
Date: 2026-12-25
Target: develop
Scope: one bounded workforce-foundation increment — normalized venue-scoped staff identity, employment episode and capability grant persistence.
Data: synthetic fixtures only. No credentials, real employee details, attendance or payroll data.

## Boundary

This schema stores opaque staff references and authorization provenance only. Authentication credentials/session storage remain in a separately reviewed identity subsystem. HORECA scheduling remains authoritative for planned shifts; HORECA Time remains authoritative for actual attendance. This schema does not add HTTP routes or enable employee login.

## SQLite migration draft

Apply only after the actual migration framework and transaction conventions are inspected. Enable foreign keys on every connection. Execute as one migration transaction; abort on any failed statement.

```sql
CREATE TABLE staff_people (
    business_id TEXT NOT NULL,
    staff_id TEXT NOT NULL,
    display_label TEXT NOT NULL CHECK (length(trim(display_label)) BETWEEN 1 AND 80),
    created_at_utc TEXT NOT NULL,
    PRIMARY KEY (business_id, staff_id)
);

CREATE TABLE staff_employment_episodes (
    business_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    episode_id TEXT NOT NULL,
    staff_id TEXT NOT NULL,
    lifecycle_state TEXT NOT NULL
      CHECK (lifecycle_state IN ('INVITED','ACTIVE','SUSPENDED','OFFBOARDED')),
    started_at_utc TEXT,
    ended_at_utc TEXT,
    created_at_utc TEXT NOT NULL,
    PRIMARY KEY (business_id, venue_id, episode_id),
    UNIQUE (business_id, venue_id, episode_id, staff_id),
    FOREIGN KEY (business_id, staff_id)
      REFERENCES staff_people (business_id, staff_id),
    CHECK (ended_at_utc IS NULL OR started_at_utc IS NULL OR ended_at_utc >= started_at_utc),
    CHECK ((lifecycle_state = 'OFFBOARDED' AND ended_at_utc IS NOT NULL)
        OR lifecycle_state <> 'OFFBOARDED')
);

CREATE TABLE staff_capability_grants (
    business_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    grant_id TEXT NOT NULL,
    episode_id TEXT NOT NULL,
    staff_id TEXT NOT NULL,
    capability TEXT NOT NULL CHECK (length(trim(capability)) BETWEEN 1 AND 100),
    granted_by_actor_id TEXT NOT NULL,
    granted_at_utc TEXT NOT NULL,
    effective_from_utc TEXT NOT NULL,
    effective_until_utc TEXT,
    revoked_at_utc TEXT,
    revoked_by_actor_id TEXT,
    revocation_reason_code TEXT,
    PRIMARY KEY (business_id, venue_id, grant_id),
    FOREIGN KEY (business_id, venue_id, episode_id, staff_id)
      REFERENCES staff_employment_episodes (business_id, venue_id, episode_id, staff_id),
    CHECK (effective_until_utc IS NULL OR effective_until_utc > effective_from_utc),
    CHECK (revoked_at_utc IS NULL OR revoked_by_actor_id IS NOT NULL),
    CHECK (revoked_at_utc IS NULL OR length(trim(revocation_reason_code)) > 0)
);

CREATE TABLE staff_identity_audit (
    business_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    audit_id TEXT NOT NULL,
    target_staff_id TEXT NOT NULL,
    target_episode_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN
      ('EPISODE_CREATED','ACTIVATED','SUSPENDED','OFFBOARDED',
       'GRANT_CREATED','GRANT_REVOKED')),
    occurred_at_utc TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    prior_state TEXT,
    new_state TEXT,
    correlation_id TEXT NOT NULL,
    PRIMARY KEY (business_id, venue_id, audit_id),
    FOREIGN KEY (business_id, venue_id, target_episode_id, target_staff_id)
      REFERENCES staff_employment_episodes (business_id, venue_id, episode_id, staff_id),
    CHECK (length(trim(reason_code)) > 0)
);

CREATE INDEX idx_staff_episode_venue_state
  ON staff_employment_episodes (business_id, venue_id, lifecycle_state);

CREATE INDEX idx_staff_grant_effective
  ON staff_capability_grants
     (business_id, venue_id, staff_id, capability, effective_from_utc, effective_until_utc);

CREATE INDEX idx_staff_audit_target_time
  ON staff_identity_audit
     (business_id, venue_id, target_staff_id, occurred_at_utc);
```

## Required transaction and authorization rules

1. Resolve business and venue from the authenticated server principal; never authorize using client-supplied scope.
2. Enforce active episode and an unrevoked, currently effective capability grant on every protected operation (default deny).
3. Create/update an episode and append its audit event in the same transaction. If the audit insert fails, roll back the state change.
4. Offboarding must revoke all active grants and revoke associated sessions in the authentication subsystem before the operation is considered complete. Preserve episode, shift and attendance references; do not cascade-delete history.
5. Suspension blocks new access and new assignments but does not rewrite historic shifts or punches.
6. Rehire creates a new episode; do not reactivate old credentials or mutate the former episode.
7. Prevent grant self-escalation: the actor must hold a separate grant-administration capability for this exact venue, and may grant only capabilities within their delegated grant ceiling.
8. Keep HR-sensitive capabilities separate from ordinary manager/roster capabilities. No absence diagnosis, wage, payroll or health attributes belong in these tables.
9. Store canonical UTC timestamps; render in the venue timezone at the presentation boundary. Reject malformed or noncanonical timestamps in application validation.
10. Audit rows are append-only by application policy. Corrections append a compensating event; never edit or delete provenance.

## Focused migration and domain test plan

- Migration creates all four tables and indexes on a fresh SQLite database with foreign keys enabled.
- Duplicate staff ID within one business is rejected; the same opaque staff ID in another business is independent.
- An employment episode cannot reference a staff ID from another business or a different episode's staff ID.
- A grant cannot reference an episode from another venue/business.
- Expired, future-effective and revoked grants do not authorize access; missing grant denies by default.
- Offboarding and grant revocation are atomic with audit writes; injected audit failure rolls back the state transition.
- Suspension/offboarding prevents new authorization but leaves historical references intact.
- A rehire creates a new episode; prior episode and grants remain unchanged.
- Cross-venue actor, unauthorized grant administrator and attempted privilege escalation are denied.
- No credentials, raw tokens, PINs, personal contact data or real staff data appear in fixtures or audit metadata.

## Integration gates

This is not a production-ready migration and must not be applied until the repository's actual Python persistence/migration structure is recovered and the above focused tests run. Do not expose routes until authentication, CSRF/origin protection, server-derived venue context, RBAC and negative tests are verified. No public backend, employee login, kiosk punch, external invitation delivery or paid service is enabled by this document.
