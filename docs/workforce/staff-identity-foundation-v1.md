# Workforce foundation: venue-scoped staff identity lifecycle (v1)

**Milestone:** 2026-12-16 — staff workforce foundations  
**Status:** architecture increment; implementation deferred because the current reachable `develop` tree exposes no verified Python application/domain source to extend.  
**Data policy:** synthetic identifiers only; €0; no external identity provider, email invitation, payroll, or employee data.

## Scope

Define the smallest staff identity aggregate needed before self-service login, onboarding/offboarding, shifts, kiosk attendance, and the manager roster can share a stable subject. This is not an authentication implementation and must not be exposed as an API until the security gates below are implemented.

## Aggregate

A staff member is a venue-owned record, not a global person profile:

- `staff_id`: server-generated opaque stable identifier.
- `venue_id`: server-derived tenant owner; immutable after creation.
- `display_name`: fictional/demo-safe label in current fixtures; production handling requires separate approval.
- `lifecycle_state`: `invited`, `active`, `suspended`, or `offboarded`.
- `created_at`, `updated_at`: server timestamps with timezone-aware UTC representation.
- `revision`: monotonically increasing optimistic-concurrency version.

Authentication identity is a separate binding (`issuer`, `subject`) with a unique constraint on the pair. Never store passwords, access tokens, recovery codes, or identity-provider secrets in this aggregate. A binding must not be accepted from an unauthenticated request as proof of identity.

## Lifecycle transitions

Allowed transitions:

| From | To | Preconditions |
|---|---|---|
| invited | active | authorized venue manager completes onboarding; identity binding is verified independently |
| invited | offboarded | authorized manager cancels onboarding |
| active | suspended | authorized manager records reason code and audit event |
| suspended | active | authorized manager explicitly reinstates; prior grants remain revoked until re-granted |
| active | offboarded | authorized manager ends venue membership |
| suspended | offboarded | authorized manager ends venue membership |

No implicit transition is allowed. Offboarding is terminal for this record; re-engagement creates a new staff record and new identifier, preserving history. State changes require expected `revision`; stale writes return a conflict and do not partially mutate data.

## Authorization and tenant boundaries

1. Resolve `venue_id` from the authenticated server-side session and verified membership, never from request JSON, query parameters, or a client-selected header.
2. Every staff lookup and mutation is constrained by both `venue_id` and `staff_id`.
3. A manager may manage identities only in a venue where they hold the explicit staff-administration grant.
4. A staff self-service principal may read only the record bound to its authenticated subject and venue; it cannot enumerate staff, change lifecycle state, or grant roles.
5. Suspension/offboarding revokes active sessions and kiosk eligibility through a transactionally recorded revocation event. Downstream projections must fail closed if revocation state is unavailable.
6. Roles/permissions are separate venue-scoped grants with their own issuer, effective interval, revision, and audit history. A staff lifecycle state is not itself a permission.

## Audit record

Append an event for each successful transition: event ID, venue ID, staff ID, prior/new state, actor subject, actor grant used, server timestamp, expected/resulting revision, and a bounded reason code. Do not place sensitive free text, medical information, or credentials in the event. Audit history is append-only; corrections are compensating events, never edits or backdating.

## Persistence constraints

- Enforce foreign keys and unique (`venue_id`, `staff_id`) identity ownership.
- Enforce unique (`issuer`, `subject`) authentication binding.
- Enforce one active identity binding per staff record.
- Perform transition, revision increment, session-revocation outbox write, and audit append in one database transaction.
- Use parameterized SQL and explicit transaction boundaries.
- Keep absence/health information out of this identity aggregate.

## Minimum implementation tests before any route is enabled

- Cross-venue staff ID read/update returns a non-enumerating denial/not-found response and changes no rows.
- Staff self-service cannot enumerate or mutate another staff record.
- Manager without the staff-administration grant cannot onboard, suspend, reinstate, or offboard.
- Duplicate identity binding and cross-venue reassignment are rejected by database constraints.
- Stale revision loses a concurrent transition without duplicate audit/outbox events.
- Offboarding/suspension atomically appends audit + revocation outbox event; simulated outbox failure rolls back the state change.
- Offboarded records cannot be reactivated; re-engagement uses a new ID.
- All timestamps are server-generated and timezone-aware; client-supplied actor, venue, or transition timestamp is ignored/rejected.
- Logs and error responses contain no credentials or sensitive staff data.

## Explicit non-goals and release gates

This increment does not implement login, invitations, email, password reset, kiosk punch flows, payroll, staff health/absence details, or public endpoints. Before implementation/exposure: inspect the actual Python package and migrations; select its existing transaction/auth conventions; implement session authentication, CSRF/origin defenses for cookie-authenticated mutations, RBAC, venue isolation, secret hygiene, rate limits, audit retention, and focused negative/concurrency tests. Kiosk attendance remains shared-kiosk-only; no mobile punches. No continuous monitoring, employee scoring, automatic discipline, fines, or wage deductions.

## Backlog handoff

1. Recover/verify the Python source and existing staff/roster domain before coding.
2. Implement this aggregate and database constraints using the existing persistence layer.
3. Add authenticated manager onboarding/offboarding commands and staff self-read with negative tenant/RBAC tests.
4. Integrate revocation with the approved kiosk-only HORECA Time boundary.
5. Add employee-visible correction/appeal and transparent access/audit information in later workforce increments.
