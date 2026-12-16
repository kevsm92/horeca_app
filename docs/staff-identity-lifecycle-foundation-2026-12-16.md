# Staff identity lifecycle — bounded foundation (2026-12-16)

Status: design contract only; no executable Python source was changed in this increment.

## Scope

Define the venue-scoped staff identity lifecycle required before adding onboarding, offboarding, employee self-service, or shift ownership. This is not an authentication implementation and does not grant access by itself.

## Identity and tenancy

- A staff identity has an immutable opaque ID, a server-owned venue ID, a lifecycle state, and created/updated timestamps.
- The initial states are `invited`, `active`, `suspended`, and `offboarded`. Allowed transitions:
  - `invited -> active` after an authorized manager completes the approved onboarding step.
  - `invited -> suspended` or `offboarded` by an authorized manager.
  - `active -> suspended` or `offboarded` by an authorized manager.
  - `suspended -> active` only after an authorized manager reactivates the identity.
  - `offboarded` is terminal; create a new identity for a later rehire rather than silently reviving historical access.
- Every lookup and mutation is scoped by the venue resolved from the authenticated server-side principal. A request-body or query-string venue ID is never an authorization input.
- Staff IDs are not credentials. Authentication credentials/session material must be stored separately, never returned by staff-list or roster endpoints, and revoked on suspension/offboarding.

## Minimum data contract

```text
StaffIdentity
  id: opaque stable identifier
  venue_id: server-derived tenant identifier
  display_name: required, bounded, plain text
  lifecycle_state: invited | active | suspended | offboarded
  position_code: optional venue-defined code
  created_at: timezone-aware UTC instant
  updated_at: timezone-aware UTC instant
  lifecycle_changed_at: timezone-aware UTC instant
  lifecycle_changed_by: authenticated actor ID
  revision: positive integer
```

Do not add date of birth, home address, national identifier, diagnosis, bank details, private contact details, or other HR-sensitive attributes to this operational identity record. Any future legally required HR records belong in a separate, more restricted domain with explicit purpose, retention, and access review.

## Authorization boundary

- Manager/owner role: may create an invitation, activate, suspend, offboard, and view operational staff identity fields for their own venue.
- Staff role: may read only their own minimal profile; no lifecycle mutation.
- Kiosk role: may resolve only the minimum active identity required for an authorized on-premises punch workflow; it cannot enumerate staff or mutate identity lifecycle.
- Cross-venue reads and writes must fail closed, including when a valid staff ID from another venue is supplied.
- A disabled/offboarded identity must not authenticate or create new work events. Historical shifts, punches, and audit records remain immutable and referentially intact.

## Mutation and audit invariants

- Lifecycle mutations require an expected revision; stale revisions return a conflict and do not write.
- Each successful transition appends an audit event with actor, venue, staff ID, prior/new state, timestamp, and reason code. Do not overwrite or delete prior audit events.
- Invalid transitions, repeated requests, unauthorized actors, and cross-venue IDs cause no partial writes.
- Offboarding revokes sessions and outstanding invitation tokens in the same transaction as the lifecycle change, or uses a transactional outbox with an explicit pending-revocation state that blocks access immediately.
- No automatic disciplinary inference, employee scoring, payroll deduction, or external notification is part of this lifecycle.

## Required focused tests before implementation is exposed

1. Valid transition matrix and terminal offboarding behavior.
2. Invalid transition rejection with no state/audit partial write.
3. Venue A manager cannot read or mutate Venue B staff, even with a guessed valid ID.
4. Staff principal can read only its own minimal profile.
5. Kiosk principal cannot enumerate or administer staff.
6. Missing/stale expected revision returns conflict; concurrent lifecycle changes permit only one winner.
7. Suspension/offboarding blocks authentication and invalidates outstanding sessions/invitations.
8. Audit append-only behavior and actor/time provenance.
9. Sensitive fields and credentials are absent from serialized responses and logs.

## Implementation boundary and dependencies

The currently inspected repository README describes a framework-neutral `horeca_ops` operational-statistics slice and explicitly says no public HTTP endpoint is exposed; the recent roster UI commit is fictional browser-side schedule data, not a staff identity backend. Repository file reads for likely Python package paths were unavailable in this run, so no assumptions are made about the current schema, test runner, or framework. Before implementing, recover the actual `develop` tree and inspect its Python persistence/auth conventions. Then implement this contract in the existing Python domain/storage layer, add focused tests, and only later expose it through authenticated venue-scoped routes.

This document is an internal engineering contract, not legal advice or a claim that onboarding/offboarding is compliant with every Belgian employment or GDPR obligation. Validate applicable retention, employee transparency, access rights, and works-council/collective-agreement requirements before using real staff data.

## Safety and cost

Synthetic identities only. No real staff data, credentials, notifications, payroll actions, external services, public endpoint, or additional spending. Do not deploy.
