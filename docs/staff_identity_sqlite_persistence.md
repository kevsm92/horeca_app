# Staff identity and capability-grant persistence (design increment)

**Status:** implementation-ready migration specification; not yet executable or security-enabling.  
**Scope:** persist the staff principals and exact capability grants consumed by `horeca_ops.staff_access.has_capability`. This does not add an HTTP route, login, password storage, or a new trust boundary.

## Design constraints

- Every identity and grant is owned by exactly one venue. Resolve the venue from the authenticated server-side session; never accept a client-supplied venue as authority.
- Store only the minimum identity fields required by this domain. Use opaque synthetic IDs in fixtures. Do not store absence reasons, diagnoses, payroll, or surveillance data here.
- Keep the existing pure policy as the final authorization decision. Persistence must return a complete principal and the matching grant; missing, ambiguous, malformed, suspended, offboarded, expired, or revoked records deny.
- Revocation is append-only: record who revoked a grant and when; do not delete or rewrite the grant. Offboarding changes identity status and revokes active grants in one transaction.
- All timestamps are UTC ISO-8601 values with an explicit offset. Convert to aware `datetime` values before calling the policy. Reject naive or malformed values.

## SQLite schema proposal

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE staff_identity (
    actor_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'SUSPENDED', 'OFFBOARDED')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (venue_id, actor_id)
);

CREATE TABLE staff_capability_grant (
    grant_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    capability TEXT NOT NULL CHECK (length(trim(capability)) > 0),
    starts_at TEXT NOT NULL,
    expires_at TEXT,
    revoked_at TEXT,
    revoked_by_actor_id TEXT,
    FOREIGN KEY (venue_id, actor_id)
      REFERENCES staff_identity (venue_id, actor_id),
    CHECK (expires_at IS NULL OR expires_at > starts_at),
    CHECK ((revoked_at IS NULL) = (revoked_by_actor_id IS NULL))
);

CREATE INDEX idx_staff_identity_venue_status
    ON staff_identity (venue_id, status);

CREATE INDEX idx_staff_grant_lookup
    ON staff_capability_grant
       (venue_id, actor_id, capability, starts_at, expires_at);
```

The composite foreign key is intentional: it prevents a grant from referring to an identity in another venue. The application must also filter every lookup by the server-resolved `venue_id`; a foreign-key constraint is not an authorization check.

## Transaction boundaries

1. **Create identity:** insert one identity in a transaction; reject duplicate IDs and invalid statuses.
2. **Grant capability:** verify the actor is active in the same venue, validate capability against the server-owned allowlist, validate aware effective dates, then insert a new immutable grant.
3. **Revoke capability:** update only `revoked_at` and `revoked_by_actor_id` where the grant is active and both venue and grant ID match. Use `BEGIN IMMEDIATE` so concurrent revocation attempts cannot both report a first revocation. A repeated request returns an explicit already-revoked result; it never restores access.
4. **Suspend/offboard identity:** in one `BEGIN IMMEDIATE` transaction, change status and set revocation metadata on every currently active grant. If any step fails, roll back both identity and grant changes.
5. **Authorize:** query the principal and exact capability grant using the server-resolved venue, parse timestamps strictly, then call `has_capability`. Do not implement wildcard or inherited role semantics in SQL.

## Required focused tests before integration

- Venue A identity cannot be loaded or granted a capability through venue B, including a forged grant ID.
- Composite foreign key rejects a grant whose actor belongs to another venue.
- Duplicate identity and duplicate grant IDs fail without partial writes.
- Expired, future-effective, revoked, suspended, and offboarded records deny through the existing policy.
- Revocation is durable across reopening the SQLite database.
- Two concurrent revocation attempts produce one first-revocation result and one already-revoked result; neither reactivates access.
- Offboarding atomically revokes grants; injected failure rolls back the status change.
- Malformed and timezone-naive timestamps fail closed.
- SQL parameters are bound; no user-controlled SQL fragments are interpolated.
- A staff identity can never read another staff member's private record through this persistence layer.

## Integration gates

Do not expose these records through an API until authenticated session binding, server-derived venue resolution, manager/employee RBAC, CSRF/origin protection for writes, session revocation, and negative tenant-isolation tests are verified. Employee self-service must be scoped to the authenticated actor; manager access must require a distinct exact capability. Keep all fixtures fictional.

## Privacy and legal review note

The Belgian Data Protection Authority's employee-data guidance emphasizes purpose limitation, proportionality, transparency, and restricting personnel-file access to authorized people with a work-related need. This design therefore excludes health diagnoses and broad monitoring fields and keeps identity/authorization separate from later HR records. Retention must be determined per record category and applicable legal obligation before production use; this document does not assert a universal retention period.

Reference: [Belgian Data Protection Authority — Processing employees' personal data](https://www.gegevensbeschermingsautoriteit.be/professioneel/thema-s/privacy-op-de-werkplek/gegevens-van-de-werknemers/verwerking-van-persoonsgegevens-van-werknemers-).
