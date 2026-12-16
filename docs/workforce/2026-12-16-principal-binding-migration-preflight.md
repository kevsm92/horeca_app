# 2026-12-16 — Staff principal-binding migration preflight

**Milestone:** define a non-destructive, evidence-based preflight for replacing legacy staff credential coupling with opaque authentication-principal bindings.

## Why this increment is documentation-only

The latest inspected `develop` head is `e076f1b2fe1c5a5d236b67f31e967f47f944653e`. Its recorded exact-head Python CI result is failed. The repository view does not expose the state of any persistent SQLite database, nor does it establish which authentication/session implementation is authoritative. The existing `2026-12-10_staff_identity.sql` creates a `staff_login.password_hash` column, while the newer workforce contract separates credentials from employment identity. Applying a guessed migration now could corrupt migration history or strand existing accounts.

No runtime migration or code change is safe until these facts are established. This preflight is intentionally read-only.

## Required evidence packet

Record the following in a restricted engineering change record; never include credential values, hashes, session tokens, staff contact details, or production row exports.

| Question | Acceptable evidence | Stop condition |
|---|---|---|
| Which migration runner is authoritative? | Repository entry point, configured migration directory and version table definition | Multiple runners or unknown schema history |
| Has `2026-12-10_staff_identity.sql` run? | Migration version ledger plus schema metadata from each known environment | Missing ledger, inconsistent environments, or uncertain history |
| Is `staff_login` used? | Static reference search and application call graph | Unknown runtime consumer |
| Who authenticates principals? | Existing session middleware/auth module and its stable opaque principal ID contract | No single owner or caller-supplied identity |
| How are venue grants resolved? | Server-side session-to-membership lookup and database constraints | Venue derived from request body/header without trusted authorization |
| Can sessions be revoked by membership? | Session storage/index and revocation semantics | No bounded membership-scoped revocation mechanism |
| Can rollback preserve data? | Backup/restore rehearsal against synthetic copy and documented forward-repair plan | Destructive or untested rollback |

Evidence must identify environment and observation timestamp. Do not query or copy production personal data to answer these questions.

## Decision matrix

1. **Migration proven unapplied everywhere:** do not edit the historical migration after it has been shared; add a new forward migration that creates the opaque binding table and constraints, and mark the old credential-bearing path as unused before any account activation.
2. **Migration applied in any environment:** create a forward-only migration. Preserve historical migration records, create bindings only from independently verified principal mappings, disable legacy credential writes, and schedule credential-column removal only after backup, retention and rollback review.
3. **Application state unknown or environments disagree:** stop. Reconcile environment inventory and migration ledgers first; do not infer state from source files.
4. **No authoritative authentication owner:** stop before binding implementation. Do not introduce a parallel password store or mint principals in the workforce domain.

## Minimum schema invariants for the later implementation

- Binding references `(venue_id, staff_id)` through a composite same-venue foreign key.
- Principal reference is opaque and owned by the authentication subsystem.
- At most one active principal binding per staff membership; uniqueness enforced in the database, not only in Python.
- Pending/inactive memberships cannot acquire operational access merely because a principal authenticates.
- Revocation is membership-scoped and preserves historical work attribution.
- Credential verifiers, recovery tokens and session secrets never appear in workforce projections, exports, audit payloads or logs.

## Required focused tests before any route is enabled

- Cross-venue binding rejected by database constraint.
- Duplicate active binding rejected under concurrent transactions.
- Revoked binding cannot access that venue; another independent venue grant remains unaffected.
- Pending and inactive membership denied despite valid authentication.
- Credential rotation does not alter role grants or employment status.
- Offboarding revokes membership-bound sessions atomically while retaining historical attribution.
- Employee and manager projections contain no credential, recovery, session, payroll or health fields.
- Migration can be applied once and safely recognized as already applied without rewriting history.

## Verification and release boundary

This increment was prepared from the inspected `develop` source and recorded CI gate only. No database state was available; no migration was executed and no tests are claimed. The exact-head Python CI result remains failed, so executable changes are blocked pending CI recovery and migration/auth-owner evidence. Synthetic data only. No invitations, external communications, production data, payments, paid services or deployment. `main` remains untouched.

**Next dependency:** recover the failing exact-head CI job, then obtain a redacted migration-ledger/schema-state attestation and identify the existing authentication principal/session owner. Only after both are verified should the forward migration be implemented.
