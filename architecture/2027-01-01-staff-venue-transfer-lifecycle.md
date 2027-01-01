# Venue transfer lifecycle for staff memberships — 2027-01-01

## Scope

A staff identity may be associated with more than one venue, but access is granted per venue. This increment defines the safe transfer boundary when a worker moves between venues in the same business. It does not change employment contracts, payroll, scheduling, attendance, or HR-sensitive records.

## Domain model

- Keep the stable staff subject separate from each venue membership.
- A membership is identified by `(business_id, venue_id, staff_id)`, has a monotonically increasing revision, and has an explicit state: `pending`, `active`, `suspended`, or `ended`.
- Membership history is append-only: `created`, `activated`, `suspended`, `ended`, and `transferred` events record actor, reason code, trusted server timestamp, prior revision, and resulting revision.
- Capability grants remain venue-specific and are never copied from the source venue to the destination venue. A destination manager must issue new least-privilege grants through the existing role-grant policy.
- Personal identity data is not duplicated into venue membership rows. Do not put absence/health details, pay rates, bank details, or private contact data in this lifecycle stream.

## Transfer transaction

A transfer is a single database transaction with a caller-supplied expected revision and idempotency key:

1. Resolve the acting manager from an authenticated session and verify the exact source-venue transfer capability.
2. Resolve both venues from trusted server-side membership/business context; reject cross-business transfers.
3. Lock the staff subject and both membership rows in deterministic `(business_id, venue_id)` order.
4. Verify the source membership is active, destination membership is absent or ended, and the expected source revision still matches.
5. End the source membership and append its immutable event.
6. Create or reactivate the destination membership as `pending`; do not activate access automatically.
7. Revoke all source-venue grants in the same transaction. Preserve their historical records and revocation provenance.
8. Write an outbox event only after the state changes are transactionally durable. A retry with the same idempotency key returns the original outcome; a different request against a stale revision fails with a conflict.
9. Commit. Destination activation and new grants require a separate explicit manager action.

If any step fails, roll back both memberships, all grant revocations, and the outbox insert. Never leave a worker active in two venues merely because a transfer request was retried.

## Read and privacy rules

- An employee may read their own membership status and venue display name only.
- Venue managers may read memberships for their resolved venue only, subject to the existing staff-directory capability.
- HR-sensitive attributes remain in separately authorized stores and are not included in directory or transfer projections.
- Ended memberships remain available only to authorized audit/HR roles under a documented retention schedule; ordinary venue directory queries exclude them.
- Do not infer presence, performance, or conduct from a venue transfer.

## Focused acceptance tests required before implementation

1. Successful same-business transfer ends source membership, creates destination pending membership, and revokes source grants atomically.
2. Cross-business transfer is denied without revealing whether the destination staff record exists.
3. A stale revision conflicts and leaves both memberships, grants, and outbox unchanged.
4. Replaying the same idempotency key returns the original result without duplicate events.
5. A different idempotency key cannot repeat a completed transfer.
6. A failure injected after source revocation rolls back source and destination state, revocations, and outbox.
7. Source grants are never copied to destination; destination access remains denied until separately granted and activated.
8. An employee self-read cannot enumerate another worker or another venue.
9. A manager with source-venue access but no destination-venue authority cannot perform the transfer.
10. Audit events retain actor, reason, revisions, and timezone-aware server timestamps without copying sensitive HR fields.

## Integration dependencies and release gate

Implementation should reuse the existing staff membership lifecycle, offboarding/revocation store, role-grant policy, and transactional outbox rather than introduce a second authorization model. Before any HTTP exposure, the service layer must resolve the actor and venue from trusted session state and enforce exact capability checks. Add persistence and concurrency tests before enabling the command. No public deployment, real staff records, external notifications, or paid services are in scope.

## Status

Architecture contract only; no executable code or tests are claimed in this increment. The repository currently contains venue-scoped identity/lifecycle and role-grant primitives, but the atomic cross-venue transfer command described here is not verified as implemented.
