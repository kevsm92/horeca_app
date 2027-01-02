# Workforce foundation: venue-scoped staff identity and lifecycle

**Milestone:** 2026-12-10 — workforce foundations  
**Status:** architecture increment only; no executable backend source was reachable for verification in this checkout.

## Scope

Define the smallest safe staff identity/lifecycle boundary before adding self-service login, shift access, time records or HR data. This document does not create accounts, credentials, real employee records, or an HTTP endpoint.

## Domain model

- `StaffIdentity`: opaque stable ID; venue ID; display name; lifecycle state (`invited`, `active`, `suspended`, `offboarded`); created/updated timestamps.
- `StaffPositionGrant`: staff ID; venue ID; position/station; role; effective-from and optional effective-until; grant/revocation actor and timestamp.
- `StaffLoginBinding`: staff ID; authentication subject from the trusted identity provider; status; created/revoked timestamps. Never store plaintext passwords or reusable invitation secrets.
- `StaffLifecycleEvent`: append-only event ID; venue ID; staff ID; event type; actor subject; timestamp; reason code; correlation ID. Keep sensitive narrative out of routine operational logs.

A staff identity belongs to exactly one venue in this initial model. Multi-venue employment requires a later explicit membership model, not reuse of a client-supplied venue field.

## Trust and authorization rules

1. Resolve the active venue from the authenticated server-side session/membership, never from request JSON, query parameters or headers supplied as authority.
2. Require an authenticated principal and an active staff identity binding before employee self-service reads.
3. Enforce venue equality in every staff, grant and lifecycle query; use compound keys/foreign keys containing venue ID where practical.
4. Separate manager administration from employee self-service. Employees may read only their own permitted profile and work records. Managers may administer only staff in their authorized venue and only within their granted role.
5. Suspension/offboarding revokes login bindings and active grants transactionally. Preserve necessary historical provenance; do not delete attendance or audit history as a side effect.
6. Grant changes are effective-dated and audited. No implicit privilege inheritance from display position, station assignment or shift assignment.
7. Do not expose diagnosis, payroll, bank, identity-document or other privileged HR attributes in the operational staff profile. Absence workflow stores category/status and dates only, with privileged access separately designed.
8. No mobile punch flow is introduced; time capture remains within the separately approved kiosk-only boundary.

## Lifecycle transitions

Allowed transitions: `invited -> active -> suspended -> active`, and `active|suspended -> offboarded`. Offboarded is terminal. Re-instatement after offboarding must create a new identity or a separately reviewed reinstatement process; never silently reactivate old credentials.

Each transition must be an atomic transaction that updates lifecycle state, revokes or enables bindings/grants as appropriate, and appends exactly one attributable lifecycle event. Repeated identical requests should be idempotent and must not create duplicate active bindings.

## Required focused tests before implementation is exposed

- Cross-venue reads and writes fail closed even when a caller guesses another venue's staff ID.
- Employee A cannot read or mutate employee B's profile or grants in the same venue.
- Non-manager cannot invite, suspend, offboard or grant roles.
- Manager from venue A cannot administer venue B.
- Offboarding revokes every active login binding and grant in the same transaction; injected failure rolls the entire transition back.
- Concurrent activation/invitation requests cannot create duplicate active bindings.
- Expired/revoked bindings cannot authenticate; suspended and offboarded identities cannot use self-service.
- Client-supplied venue IDs are ignored for scope selection.
- Audit events cannot be updated/deleted through application commands and record the authenticated actor and server timestamp.
- Routine profile responses omit privileged HR fields.

## Implementation sequence

1. Add SQLite schema with venue-scoped foreign keys and uniqueness constraints.
2. Add domain service for lifecycle transitions with explicit transaction boundaries.
3. Add repository tests for tenant isolation, uniqueness and rollback.
4. Add authenticated Python route only after the existing HTTP framework, session model, CSRF/origin policy and role authorization have been inspected and verified.
5. Add employee self-service reads only after those route security tests pass.

## Verification and release constraints

The reachable `develop` README describes a framework-neutral `horeca_ops` KPI slice and explicitly says it has no public HTTP endpoint; the repository source tree and test runner were not available through the current file-fetch path. Therefore no executable change or test result is claimed by this milestone. Keep all work synthetic and offline. Do not deploy, provision credentials, enable payroll, contact staff or incur spend.
