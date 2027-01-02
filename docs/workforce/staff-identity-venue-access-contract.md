# Staff identity and venue-scoped access contract

**Status:** architecture contract; not an implemented authentication system  
**Scope:** first workforce-foundation increment (2026-12-19)  
**Data policy:** fictional fixtures only; €0; no external identity provider or outbound invitations.

## Decision

Separate a person's staff identity from their venue-specific employment relationship and from the permissions granted at that venue. A global account identifier must never imply access to every venue where the person has a staff record.

## Logical records

- `StaffIdentity`: opaque UUID, normalized login identifier reference, display name, lifecycle state (`pending`, `active`, `suspended`, `offboarded`), created/updated timestamps.
- `VenueMembership`: opaque UUID, `venue_id`, `staff_identity_id`, membership state, effective-from/to timestamps. Unique active membership per (venue, identity).
- `RoleGrant`: opaque UUID, `venue_id`, `staff_identity_id`, role key, grantor identity, granted-at, optional expiry/revocation timestamp and reason. Grant and revoke are append-only events; do not overwrite provenance.
- `AuthenticationCredential`: separate security-owned record keyed to identity; store only a modern password hash or external subject reference, never plaintext credentials. Credential lifecycle and recovery must be implemented by a reviewed authentication component, not by this domain contract.

## Invariants

1. Every membership and role grant is explicitly venue-scoped; the venue is derived from the authenticated server-side session, never trusted from a request body, query parameter or client-selected header.
2. A role grant is valid only when its identity has an active membership in the same venue and the grant is active at the request time.
3. A caller may administer grants only with an explicit venue-scoped staff-administration permission. A user cannot grant, elevate or revoke their own permissions.
4. Offboarding revokes active venue memberships and role grants in one transaction; historical events remain available to authorized audit readers.
5. Suspended/offboarded identities cannot authenticate into staff workflows. Suspension and offboarding do not erase audit history.
6. Cross-venue object lookups must not reveal whether another venue's identity or membership exists; return the same not-found/denied behavior.
7. Display names are not identifiers. Use opaque IDs for references; avoid storing date of birth, home address, diagnosis or other unnecessary personal data in this slice.
8. No employee scoring, location tracking, inferred attendance, automatic sanctions or payroll deductions are in scope.

## Authorization evaluation

For each protected request, resolve the authenticated principal, then the active venue membership, then the current role grants for that same venue, then the action-specific permission. Deny by default. Cache invalidation must occur on grant revocation, membership suspension and offboarding; until a revocation-aware session mechanism exists, do not expose protected routes.

## Minimal acceptance scenarios for implementation

- Active member with a matching venue grant is authorized.
- Same identity without membership in the selected venue is denied.
- Grant for venue A never authorizes an action in venue B.
- Expired/revoked grant and suspended/offboarded membership are denied.
- Self-grant and unauthorized grant administration are denied.
- Offboarding atomically revokes access while preserving grant history.
- Concurrent grant revocation and request authorization cannot leave a long-lived stale privilege.
- Responses do not disclose cross-venue identity existence.

## Explicit non-goals and release gates

This document does not create login, sessions, password reset, invitations, HTTP routes, database migrations or a production-ready RBAC implementation. Before any route is exposed, implement and test credential handling, session revocation, CSRF/origin protections for browser mutations, rate limiting, venue resolution, permission checks, audit events, secret hygiene and cross-tenant negative tests. Staff self-service must expose only the authenticated employee's own permitted records. Manager access requires a separately reviewed permission matrix.

## Next dependency

Implement the SQLite schema and transactional membership/role-grant service behind an authenticated server-derived venue context, then add focused tenant-isolation and offboarding tests before connecting staff UI.
