# Staff credential rotation boundary — 2026-12-29

## Scope

Define one bounded staff-foundations increment: safe offline credential rotation for an already provisioned, active fictional staff login. This is a persistence contract only. It adds no login route, password-reset email, session cookie, credential generation, external communication, or production authentication claim.

## Verified baseline

- `backend/migrations/2026-12-10_staff_identity.sql` stores a venue-scoped `staff_login` row with `credential_version`, `disabled_at_utc`, and a password-hash field.
- The migration's composite foreign key binds a login to a staff member in the same venue; normalized login uniqueness is venue-scoped.
- `backend/test_staff_identity_schema.py` checks duplicate login rejection and cross-venue membership references.
- `backend/test_staff_login_activation_guard.py` verifies that onboarding/suspended members cannot receive a login and disabled credentials cannot be re-enabled after suspension.
- The latest `develop` commit is `f5b1477c561903de6036032bd88d853e8ad4f28f`; the preceding increment specifies transactional identity/capability persistence. No dedicated credential-rotation store or test file was present in the inspected backend directory.

## Rotation command contract

Implement a dedicated offline SQLite command with explicit inputs: trusted server-resolved venue and staff-login IDs, expected credential version, a precomputed password hash, request/event ID, actor ID, and an aware server timestamp.

1. Reject a nested transaction; acquire `BEGIN IMMEDIATE` before reading the login.
2. Resolve the login by both venue and login ID. Verify its staff member is active, the login is enabled, and its stored credential version equals the expected version.
3. Accept only a hash produced by the separately approved password-hashing boundary (Argon2id in the current schema/test convention). Never accept or persist plaintext passwords, recovery codes, or tokens in this command.
4. Update the hash and increment `credential_version` exactly once with a compare-and-swap predicate over venue, login ID, active staff status, enabled state and expected version. A concurrent/stale request must conflict.
5. Append a minimal immutable `staff_audit_event` recording `credential_rotated`, actor, subject, UTC timestamp and request ID. Do not include the hash, password, login secret or reset token in audit metadata.
6. Commit both update and audit event atomically. Any audit uniqueness failure or injected database error rolls back the credential update.
7. Return only login ID, venue ID, new credential version and rotation timestamp. Do not return the hash.
8. Rotation invalidates sessions bound to the previous credential version. Because no verified session store/invalidation integration is present at this boundary, callers must not treat this persistence command alone as sufficient to enable authenticated login; session-version checks remain a mandatory integration dependency.

## Required focused tests before implementation is accepted

- Active same-venue login rotates and increments version by exactly one.
- Wrong venue, unknown login, disabled login, onboarding/suspended/offboarded staff, and stale expected version fail without mutation.
- Two independent SQLite connections racing the same expected version yield exactly one successful rotation; the loser observes a version conflict.
- Duplicate audit event ID rolls back the hash and version update.
- A failure after the update but before audit insertion leaves both tables unchanged.
- Naive/malformed timestamps and malformed/non-Argon2id hash representations are rejected.
- Audit rows contain no credential material; returned values contain no hash.
- Existing activation guard, venue-scoped uniqueness and offboarding tests continue to pass.

## Security and privacy boundaries

- Use fictional identities and test hashes only.
- No email/SMS reset flow, public endpoint, password policy/legal claim, real account credential, or external identity provider.
- The caller must enforce exact manager/HR capability for assisted reset, or a separately authenticated self-service proof for employee-initiated rotation. Never let a client choose actor, venue, or authorization scope.
- Do not expose password hashes in employee or manager read projections.
- Do not weaken the existing rule that disabled credentials cannot be re-enabled after suspension/offboarding.

## Next dependency

Implement the command and its independent-connection race/rollback tests in the backend, then integrate credential-version validation with a verified server-side session store. Only after session revocation, CSRF/origin defenses, throttling, password-hashing verification and tenant/RBAC tests pass may a login route be considered.