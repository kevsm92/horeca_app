# Venue-scoped staff identity lifecycle contract

Status: proposed domain contract only. This document does not create accounts, grant access, or expose an endpoint. Examples and identifiers must remain synthetic until security and privacy approval.

## Bounded scope

Define the lifecycle of a staff identity independently from shift attendance: invitation pending, active, suspended, and offboarded. Employment status and authentication status are distinct. A former worker's historical shift and audit references must remain attributable, while their interactive access is revoked.

## Core records

- `staff_identity`: opaque ID, venue ID, display name, lifecycle status, created-at and updated-at timestamps.
- `venue_membership`: staff ID, venue ID, membership status, effective-from and effective-until instants.
- `role_grant`: staff ID, venue ID, role key, grantor, granted-at, optional expiry, and revocation provenance.
- `lifecycle_event`: append-only event ID, actor, target, action, server timestamp, reason code, and correlation ID.

Do not put passwords, session tokens, personal contact details, sickness diagnosis, payroll data, or national identifiers in these domain records. Authentication credentials belong to a separate identity subsystem; privileged HR attributes belong in a separately authorized store.

## State transitions

- Pending invitation → active only after an authenticated acceptance flow and explicit venue membership.
- Active → suspended by an authorized venue manager or security control; suspension immediately blocks new sessions and invalidates existing sessions for that membership.
- Active or suspended → offboarded by an authorized manager with an effective timestamp; all venue role grants are revoked and all sessions scoped to that membership are invalidated.
- Offboarded is terminal for that identity. Re-engagement creates a new membership lifecycle with explicit approval; it must not silently reactivate stale grants.
- Every transition appends an immutable lifecycle event. Corrections append a superseding event with provenance; no backdating or deletion.

## Authorization invariants

1. Venue scope is derived from the authenticated principal and membership, never trusted from a request body.
2. A manager can administer only memberships in venues where they hold the explicit staff-administration permission.
3. A manager cannot grant a role equal to or more privileged than their own effective grant.
4. Role grants are venue-bound and time-bounded; expired or revoked grants confer no access.
5. Suspension/offboarding revocation must be checked on every authenticated request or through a revocation mechanism with a documented, bounded cache lifetime. Do not rely solely on a long-lived JWT claim.
6. Cross-venue identifiers return a non-enumerating denial.
7. Historical operational records remain readable only under their own current authorization policy; offboarding is not a blanket right to erase audit provenance.

## Minimal acceptance tests before implementation

- Invitation acceptance cannot activate a different venue's membership.
- A non-manager cannot create, suspend, offboard, or grant roles.
- A manager cannot grant a role they do not hold or administer another venue.
- Suspension and offboarding revoke active sessions, not merely future logins.
- Revoked and expired grants fail authorization immediately within the documented revocation bound.
- Concurrent role revocation and protected request cannot permit a stale privilege escalation.
- Repeated lifecycle commands with the same idempotency key do not create duplicate transitions.
- Offboarding preserves historical shift/event references while preventing interactive access.
- Lifecycle audit records cannot be edited or deleted by ordinary managers.
- Logs and error responses do not disclose whether a cross-venue staff identifier exists.

## Dependencies and non-goals

Requires verified session authentication, server-derived venue context, role hierarchy, session revocation, transactional audit storage and CSRF protection for cookie-authenticated writes. Do not implement self-service account creation, email invitations, external identity providers, payroll, automated discipline, employee scoring, or production personal data as part of this slice. No external communications or costs are authorized.
