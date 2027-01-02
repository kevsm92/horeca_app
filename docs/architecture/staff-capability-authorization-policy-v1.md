# Staff capability authorization policy v1

Status: implementation-ready policy specification; not an implemented authentication or HTTP boundary.
Date: 2026-12-25
Target branch: develop
Scope: one bounded workforce-foundation increment — deterministic evaluation of venue-scoped capability grants.

## Why this slice

The existing staff identity lifecycle contract defines venue-scoped grants, active employment status, default-deny access and revocation. The repository paths inspected for this run contain operational-statistics domain code and tests, but no verified staff persistence, authentication/session module, HTTP application or staff authorization implementation. This document turns the grant rules into a deterministic policy contract that can be implemented and unit-tested when those prerequisites exist. It does not expose a route or claim access is currently enforced.

## Inputs to the policy evaluator

The evaluator accepts server-resolved, immutable snapshots:

- principal: authenticated subject ID, authentication state, and session revocation/version state;
- staff identity: opaque staff ID, lifecycle state, and business membership;
- requested venue: resolved from the authenticated principal's authorized venue context, never trusted from a request-body or query parameter;
- capability: a stable namespaced action such as `roster.read`, `roster.write`, `attendance.manager_read`, or `hr.absence_sensitive.read`;
- grants: grant ID, subject, business, venue, capability, effective-from, optional effective-until, revoked-at, issuer and grant revision;
- evaluation instant: server UTC time, timezone-aware.

The caller must not supply its own evaluation instant, staff status, venue membership or grant list. These are loaded by trusted server-side services.

## Decision algorithm

Return an explicit allow/deny decision with a stable reason code. Apply checks in this order; any missing, stale or ambiguous security input fails closed:

1. Reject unauthenticated, revoked or expired sessions.
2. Reject missing/ambiguous venue context or a venue not bound to the authenticated principal.
3. Reject suspended, offboarded or otherwise inactive staff identities.
4. Reject missing or inactive business membership for the requested venue.
5. Reject unknown capability names (no wildcard or implicit role inheritance).
6. Select grants matching the exact subject, business, venue and capability.
7. A grant is effective when `effective_from <= now`, `effective_until is null OR now < effective_until`, and `revoked_at is null OR now < revoked_at`. Intervals are half-open; expiry at the boundary denies access.
8. Allow only when at least one exact matching grant is effective and its issuer/revision provenance is valid. Otherwise deny.

There are no wildcard venue grants in v1. A business-wide role must be materialized as explicit venue grants by a separately authorized administrative operation. A grant for one capability never implies another capability. Conflicting or duplicate grants do not elevate access; they are deduplicated by immutable grant ID and evaluated as exact matches.

## HR-sensitive separation

Ordinary roster and attendance capabilities must not include diagnosis, medical documents, payroll identifiers, bank details or other privileged HR fields. Sensitive absence status/dates, if later approved, require the distinct `hr.absence_sensitive.read` capability and a separately audited purpose. Do not place sensitive fields in ordinary staff, roster, dashboard or audit response objects. No capability authorizes automated penalties, wage deductions, employee scoring or camera-based monitoring.

## Mutation and revocation semantics

- Grant creation/revocation is a transaction that records the grant mutation and append-only audit event together.
- The audit event records actor ID, target ID, business/venue, capability, grant revision, action, reason code and server timestamp; it does not duplicate credentials or sensitive HR values.
- Role/grant revocation increments an authorization revision and invalidates affected sessions/caches. If revocation state cannot be checked, deny.
- Offboarding/suspension immediately denies new requests and revokes sessions/kiosk eligibility. Historical records remain attributable; no cascade deletion.
- A manager cannot grant capabilities they do not themselves hold authority to delegate. Self-grant and privilege escalation are denied.
- All writes use expected revision / compare-and-swap semantics. A stale revision returns a conflict and changes nothing.

## Required focused tests before any route is enabled

1. Unauthenticated and revoked session -> deny.
2. Active grant for venue A -> allow only in venue A; venue B -> deny.
3. Client-supplied venue override -> ignored or rejected; server-resolved venue remains authoritative.
4. Grant not yet effective, expired at exact boundary, or revoked -> deny.
5. Suspended/offboarded identity or inactive venue membership -> deny despite a matching grant.
6. Exact capability grant -> allow; sibling capability and wildcard string -> deny.
7. Missing grant store, stale authorization revision or failed revocation lookup -> deny.
8. HR-sensitive capability absent -> ordinary manager cannot read sensitive absence fields.
9. Self-grant or grant by an issuer without delegation authority -> deny with no mutation.
10. Concurrent grant updates using the same expected revision -> at most one succeeds; loser receives conflict.
11. Audit write failure -> grant mutation rolls back.
12. Revocation invalidates the relevant session/cache before the next protected operation.
13. Duplicate/replayed grant mutation idempotency key -> no duplicate grant or audit mutation.
14. Audit payload contains no password, PIN, session token, invitation token or unnecessary personal data.

## Integration gate

Do not wire this evaluator to a public or browser-facing route until a Python persistence layer, authenticated principal/session, CSRF and browser-origin protection, server-derived venue resolution, transactional audit storage and the negative tests above are verified. No mobile attendance-punch route is permitted; clock-in/out and breaks remain shared venue-kiosk-only. Use synthetic identities exclusively.

## Dependencies / next increment

Implement the pure evaluator and its unit tests alongside the first verified staff identity/grant persistence module. Then add transaction-backed grant mutation and revocation tests. Only after authentication, CSRF, venue isolation and RBAC gates pass may a manager-only staff/roster route consume this policy. No real staff onboarding, external invitations, communications, payroll, deployment or additional spending is authorized by this specification.
