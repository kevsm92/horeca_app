# 2026-12-16 — Staff credential-storage separation review

**Scope:** one focused workforce-foundation security increment. This is a source review and remediation contract; no credential subsystem or authentication endpoint is implemented here.

## Verified source finding

The current `develop` tree contains:
- `backend/migrations/2026-12-10_staff_identity.sql`, which creates `staff_login` with a `password_hash` column and venue-scoped normalized login uniqueness;
- `docs/workforce/2026-12-16-staff-identity-access-contract.md`, which defines a separate `principal` and explicitly says credentials belong to the authentication subsystem, not staff rows;
- `horeca_ops/staff_identity.py` and `horeca_ops/staff_directory.py`, which are pure domain helpers and explicitly delegate persistence/authorization to callers.

The migration therefore does not yet match the newer principal/role-grant boundary: it couples a staff employment record to a locally managed credential hash. A password hash is not plaintext, but it is still authentication material and expands the blast radius of staff-directory database access. This review does not establish that the table is used by a running application.

## Required target boundary

1. Authentication subsystem owns credential verifiers, password reset/recovery state, login throttling, session issuance and credential rotation.
2. Workforce domain stores only an opaque `principal_id` binding to a venue membership/staff identity; it must not read or return credential verifiers.
3. Venue grants are independent authorization edges. Authentication of a principal never implies access to every venue or every staff record.
4. A staff member can exist before a principal is linked; offboarding revokes venue grants and membership-bound sessions without deleting historical work records.
5. Credential recovery must not be used to activate a pending membership or change a role. Membership activation remains a separately authorized, audited command.

## Migration decision

Do not silently edit or replay the existing dated migration. Before any application implementation:
- confirm whether `staff_login` has ever been applied to a persistent database (currently no database state was available to inspect);
- if unapplied, replace it in a new migration with a `staff_principal_binding` table containing opaque principal ID, staff ID, venue ID, binding status, created/revoked timestamps and a same-venue composite foreign key;
- if already applied, use a forward-only migration: create the binding table, migrate only verified principal references, disable legacy credential writes, and remove the credential column only after backup/rollback and data-retention review;
- never copy password hashes into logs, audit metadata, exports or synthetic fixtures;
- preserve old migration history and never rewrite production history.

## Focused acceptance tests before implementation

- Staff directory queries cannot select credential verifier columns.
- A principal binding cannot reference a staff member in another venue (database-enforced composite foreign key).
- One active binding per staff membership and principal is enforced transactionally.
- Pending or offboarded membership cannot gain access merely by authenticating successfully.
- Revoking a binding invalidates only sessions for that venue membership; another venue grant for the same principal remains independent.
- Credential reset/rotation does not alter staff role grants or employment state.
- Offboarding revokes binding/grants atomically while preserving historical attribution.
- All credential and recovery fields are excluded from staff self-service and manager operational projections.

## Verification limits and next dependency

The repository tree and the relevant SQL/domain files were inspected on the current `develop` head. No local SQLite migration execution or Python test command was available in this run, so no test pass is claimed and no executable schema change is made. The repository's latest recorded CI evidence remains a collection/import failure; the exact current head's green test state is not established.

Next dependency: determine migration application state and locate the actual Python authentication/session owner. Then implement the principal-binding migration and tests as a separate atomic increment. Do not expose routes until session, CSRF, venue resolution, authorization, tenant-isolation and secret-hygiene gates pass.

All examples remain synthetic. No external communications, credentials, real employee data, paid services or deployment were used. `main` is not a target for this work.
