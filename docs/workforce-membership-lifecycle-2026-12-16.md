# Workforce foundation increment — 2026-12-16

Status: design increment only; no runtime behavior is enabled by this document.

## Scope: venue-scoped staff identity lifecycle

This increment defines the smallest safe identity/lifecycle boundary needed before staff self-service or roster mutation. It deliberately does not implement authentication, payroll, attendance capture, or employee health records.

### Identity and tenancy

- A staff identity is keyed by an opaque, stable staff ID and belongs to exactly one venue membership.
- A person may have memberships at multiple venues, but each membership has independent status and grants. Never infer cross-venue access from a shared email address.
- Every request resolves the venue from the authenticated server-side membership. A client-supplied venue ID is a filter at most, never an authorization source.
- Store only the minimum identity fields required by the venue workflow. Use synthetic identities in development and tests.

### Lifecycle state machine

Allowed membership states:

`invited -> active -> suspended -> active`
`active -> offboarded`
`invited -> revoked`

Rules:
- State transitions require an authorized manager/owner action and an expected revision.
- Offboarding and revocation are terminal for that membership; re-engagement creates a new membership record rather than reactivating historical access.
- Suspension/offboarding revoke active sessions and prevent new grants and roster mutations immediately.
- Historical shifts, punch events and audit provenance remain immutable; identity deletion must not cascade-delete operational evidence.
- An invitation is only a pending internal record. This milestone sends no email, SMS, or external notification.

### Role grants

- Separate membership status from role grants.
- Grants are venue-scoped, explicit, revocable and auditable, with grantor, timestamp and reason.
- Initial roles: `staff`, `shift_manager`, `venue_manager`, `owner`.
- Staff may read only their own permitted profile and work records. Managers may read operational records only for their venue and only as required by their role. Privileged HR attributes are out of scope and must not be added to general staff records.
- Deny by default; do not treat a UI-hidden control as authorization.

### Concurrency and audit invariants

- Every mutation supplies an expected membership revision; stale revisions return a conflict and do not partially apply.
- Persist the state change and append-only audit event atomically.
- Audit events identify actor membership, target membership, venue, action, previous/new state, revision, timestamp with timezone, and a bounded reason. Never log passwords, session tokens or unnecessary personal data.
- Duplicate idempotency keys must not create duplicate transitions.

### Required focused tests before implementation is enabled

1. A membership from venue A cannot be read or changed under venue B, including guessed IDs.
2. Staff cannot grant roles, suspend memberships, or read another worker's private profile.
3. A manager cannot mutate a membership outside their venue.
4. Suspended, revoked and offboarded memberships cannot authenticate or mutate; session revocation is verified.
5. Concurrent updates using the same revision yield exactly one success and one conflict.
6. State transition and audit append roll back together on storage failure.
7. Replaying an idempotency key does not duplicate the transition.
8. Offboarding preserves historical shifts and punch evidence without exposing unrelated HR data.

## Deferred dependencies

- Implement only after the actual authentication/session and venue-membership storage contracts are inspected.
- Bind revocation to the verified session store; do not invent a parallel token/session mechanism.
- Add employee self-service reads only after object-level authorization and own-record tests pass.
- Roster and kiosk attendance remain separate domains. A scheduled shift is never evidence of presence; no mobile punch workflow is introduced.
- Belgian employment, sector CBA and GDPR review is required before enabling production employee data or any monitoring, absence, pay, or disciplinary workflow.

## Safety boundary

Synthetic data only. No external invitations, communications, payroll exports, payment activity, deployment, or additional spend. This is an internal engineering design note, not a legal compliance determination.
