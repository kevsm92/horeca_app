# Staff offboarding and access-revocation contract

Status: architecture increment; not an implemented or deployed feature.
Date: 2026-12-17
Data policy: fictional fixtures only; €0; no external identity provider.

## Scope

Define the minimum safe lifecycle boundary for venue-scoped staff accounts before implementing onboarding/offboarding endpoints. This document does not assert that the current repository has an authenticated HTTP API. The current repository README describes operational KPI logic as framework-neutral and explicitly release-gated from public HTTP exposure.

## Lifecycle

A staff employment/engagement record and an authentication principal are separate concepts. A staff record may be `invited`, `active`, `suspended`, or `ended`; an account may independently be `pending`, `enabled`, or `revoked`. Only an authorized venue manager may initiate a lifecycle transition, and the server must derive the venue from the authenticated principal.

Offboarding is an explicit, audited transition, not deletion:
1. Validate manager authority and that the target belongs to the manager's resolved venue.
2. Require an expected record revision; reject stale writes with a conflict.
3. Set the engagement to `ended`, record the effective timestamp and actor, and revoke all sessions/credentials for that principal in the same transaction (or fail closed if atomic revocation cannot be guaranteed).
4. Preserve operational provenance needed for lawful business records, but immediately deny interactive access. Do not cascade-delete shifts, punch history, task evidence, or audit events.
5. Return a minimal result; never disclose credential/session material.

## Authorization and isolation invariants

- No client-supplied venue ID is an authorization input.
- Staff may read only their own permitted profile and operational records; managers may administer only staff in their own venue and within their role grant.
- Cross-venue target IDs must behave as not found (or another deliberately non-enumerating denial) and must not mutate data.
- Revoked, ended, suspended, or disabled principals cannot establish a new session or use an existing session.
- Session revocation must be checked server-side on authenticated requests; a stale client cookie is not authority.
- Every state change records actor, venue, subject, prior/new state, timestamp, and revision. Audit records are append-only.

## Concurrency and failure handling

Use optimistic revision checks for lifecycle transitions. A repeated identical offboarding request must be idempotent and must not create duplicate audit transitions. If session revocation and engagement update cannot commit atomically, deny access first and leave a recoverable, auditable pending-revocation state; never report successful offboarding while a usable session remains.

## Privacy and employment safeguards

Do not collect diagnoses or infer performance. Keep privileged HR fields separate from ordinary staff directory data. Do not automatically impose penalties, wage changes, or disciplinary findings. Provide an employee-visible status/correction route where applicable. Define retention by record class and applicable Belgian employment, sector, and GDPR requirements before production use.

## Focused acceptance tests required before implementation is exposed

1. Same-venue manager can end an active fictional staff record with the current revision.
2. Stale revision returns conflict and leaves both record and audit log unchanged.
3. Cross-venue manager cannot end or enumerate another venue's staff.
4. Ended/revoked principal cannot log in; previously issued sessions are rejected on the next request.
5. Repeating the same request is idempotent.
6. Simulated transaction/revocation failure fails closed and never reports completed revocation.
7. Audit event contains actor, subject, venue, timestamp and revision but no credentials or unnecessary HR data.
8. Staff cannot end another staff member or elevate their own role.

## Implementation gate

Before coding, inspect the latest `develop` source for its actual Python persistence, authentication/session model, venue resolver, role grants, and transaction boundaries. Reuse those components; do not introduce Node/Express or a second database. Implement the transition and focused tests together. Keep the route private until authentication, CSRF, authorization, tenant isolation, secret hygiene, and regression tests are verified. No public deployment, real staff records, external communications, or paid services.
