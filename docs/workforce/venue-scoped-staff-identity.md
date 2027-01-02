# Workforce foundation: venue-scoped staff identity contract

Status: architecture increment, 2026-12-21. This document is a design contract, not an implemented or security-approved authentication system.

## Scope

Define the minimal staff identity and employment-access boundary needed before adding employee self-service, shifts, kiosk punches, breaks, or HR records. Use fictional fixtures only. Do not expose an HTTP endpoint from this milestone.

## Identity and tenancy

- A staff identity has an immutable opaque `staff_id`; it is not an email address, phone number, payroll identifier, or venue-local display name.
- A staff membership binds `staff_id` to exactly one `venue_id` and has an explicit lifecycle: `invited`, `active`, `suspended`, or `offboarded`.
- Membership status is authoritative for access. Offboarding revokes venue access immediately; it must not delete historical shifts, punches, break events, task completion, or audit provenance.
- A person may have memberships at multiple venues, but each request must resolve one venue from the authenticated server-side session. Never accept a client-supplied venue as an authorization decision.
- Staff profile data is limited to operationally necessary fields (display name and optional work contact). Keep contract rates, absence status, and other privileged HR data in separate access-controlled domains.

## Role grants

- Grants are venue-scoped and explicit: `owner`, `manager`, `supervisor`, `staff`, and narrowly scoped operational roles such as `kitchen` or `bar`.
- A grant records grantor, grantee, venue, role, creation time, optional expiry, and revocation provenance.
- Role names are not trusted from request payloads. Authorization checks must evaluate active membership and active grants on every protected operation.
- Staff may read only their own permitted profile and work records. Managers may read operational roster data only for venues where they hold the required grant. Privileged HR fields require a separate capability.

## Lifecycle invariants

1. An offboarded or suspended membership cannot authenticate for that venue or create new work events.
2. Revoking a grant cannot rewrite historical actor attribution.
3. Re-inviting a person creates a new membership lifecycle or an explicitly audited reactivation; it must not silently restore revoked grants.
4. A staff identity cannot be used to cross venue boundaries by changing an identifier in a URL or payload.
5. Historical records retain the original venue and actor references; deletion/retention is handled by a separately approved policy, not cascade deletion on offboarding.

## Required focused tests before implementation is exposed

- Active member can access only the venue selected by the authenticated server session.
- Same staff identity with memberships in two venues cannot read across venues.
- Suspended and offboarded memberships are denied even if an old role grant remains.
- Revoked/expired grants deny access; a staff role cannot read another employee's restricted HR fields.
- Offboarding blocks new punches/tasks but leaves prior event provenance intact.
- Client-supplied `venue_id`, role, actor ID, or membership status cannot override server-resolved values.
- Concurrent grant revocation and protected mutation must fail closed (transactional authorization check).

## Security and delivery gates

This contract does not establish authentication, session security, CSRF protection, route authorization, or production readiness. Before any HTTP exposure, implement authenticated sessions, server-derived venue context, RBAC checks, CSRF/origin defenses for cookie-authenticated writes, secret hygiene, audit events, and negative tenant-isolation tests. No mobile punch flow: attendance capture remains kiosk-only per product direction.

No real staff data, payroll data, external communications, paid services, or deployment is authorized by this design.
