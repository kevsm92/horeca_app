# Venue capability-grant lifecycle (v1)

Date: 2026-12-16
Status: implementation-ready policy specification; not an implemented authorization service
Target branch: `develop`
Data policy: synthetic fixtures only; €0 incremental spend.

## Purpose and boundary

Define the lifecycle of staff permissions independently from staff identity and authentication. An ACTIVE staff membership does not itself confer manager, kiosk, roster-editing or HR access. This increment specifies grant semantics only; it does not add HTTP routes or claim that authentication/RBAC is deployed.

## Grant record

Each grant contains:
- immutable opaque grant ID;
- tenant/business ID and exactly one venue scope (business-wide grants require a separately reviewed explicit scope type);
- subject staff-membership ID;
- capability identifier from a server-maintained allowlist;
- effective-from and optional expires-at instants (timezone-aware UTC storage);
- status: ACTIVE, REVOKED or EXPIRED (expiry is derived from server time; no client status flag);
- issuer principal, issued-at server timestamp and reason code;
- optional revoker, revoked-at server timestamp and revocation reason;
- monotonic revision for optimistic concurrency.

Never store a role label as the authorization primitive. UI roles are projections of capability sets. Never accept capability names, issuer identity, venue authority or effective timestamps from an untrusted client without server-side validation.

## Grant lifecycle

1. A venue manager with `staff.permissions.grant` may issue only capabilities they are explicitly permitted to delegate.
2. A grant becomes effective only when its validated start instant is reached and its subject has an ACTIVE membership in the same venue.
3. Expiry is enforced at authorization time, even if a cleanup job has not run.
4. Revocation is immediate, append-only audited and invalidates affected sessions/capability caches. If revocation cannot be confirmed, protected operations fail closed.
5. Re-issuing a revoked or expired capability creates a new grant ID; old grants are never edited back to ACTIVE.
6. Grant mutation requires expected revision and idempotency key. A stale revision returns conflict without partial mutation.
7. No self-grant, privilege escalation, cross-venue delegation or grant by an actor lacking delegation authority.

## Authorization evaluation

For each request, resolve the principal, active membership and venue on the server. A capability is allowed only if exactly one applicable active membership exists, the grant matches the subject and venue, current server time is within the effective interval, the grant is not revoked, and the actor's requested operation is within the capability policy. Missing or ambiguous context is deny-by-default.

The client may send a venue selector for navigation, but it is never evidence of authority. Record identifiers must be looked up under the already-resolved tenant and venue scope, not globally and then trusted.

## Separation and privacy

- HR-sensitive capabilities (contract/pay data, absence administration) are separate from ordinary roster and operational manager capabilities.
- Staff self-service grants are limited to own permitted records; they cannot read another worker's data or manage grants.
- Kiosk device identity is not a staff capability and cannot inherit a prior worker's session.
- Do not place email, phone, national identifiers, absence diagnosis, pay rates or credential material in grant rows or audit payloads.
- No mobile punch capability is defined. Attendance punches remain shared venue-kiosk-only under the separate HORECA Time boundary.

## Focused acceptance tests required before implementation is enabled

1. Same-venue authorized manager can grant a delegable capability; unauthorized actor is denied.
2. Actor cannot grant a capability they do not hold or are not permitted to delegate.
3. Venue A cannot grant, inspect, revoke or infer grants for venue B.
4. INVITED, SUSPENDED and OFFBOARDED memberships cannot exercise grants.
5. Grant before effective-from is denied; grant at/after expiry is denied using server time.
6. Revocation takes effect immediately and invalidates protected session/capability state.
7. Replayed idempotent grant/revoke does not create duplicate state transitions or audit events.
8. Concurrent updates with stale revisions fail without partial changes.
9. Staff self-service cannot grant capabilities; ordinary roster output excludes HR-sensitive grants.
10. Missing principal, ambiguous venue, unavailable revocation state and unknown capability all fail closed.

## Dependencies and rollout gate

Implement persistence and a pure policy evaluator first, then transactional grant/revoke services and the tests above. Integrate with the verified authenticated principal and venue resolver only after those dependencies exist. Do not expose routes until session security, CSRF/origin protection, tenant isolation, RBAC negative tests and secret hygiene are verified. No public backend, real staff records, external identity provider, paid service, payroll action or external communication is authorized by this specification.

## Open decisions

- Maintain a versioned server-side capability catalogue and explicit delegation matrix.
- Define retention/deletion periods with Belgian GDPR and employment-law review before real data.
- Decide whether business-level administration requires a distinct capability and scope type; do not simulate it by omitting venue checks.
