# Workforce foundation: identity and access boundary

Status: design contract for the first workforce implementation slice.
Date: 2026-12-16.
Scope: venue-scoped staff identity and role grants. This document does not assert that an HTTP API, authentication flow, or staff database is implemented.

## Security principal

A staff principal is an authenticated account identifier. It is not a display name, email address, employee number, or shift record. Resolve the principal from the authenticated server-side session; never accept a principal or venue identifier supplied by a browser as authority.

## Tenant boundary

Every staff record and role grant belongs to exactly one venue. Every read and write must derive the active venue from trusted server-side membership context and constrain the storage query by that venue. A caller's requested venue, URL parameter, body field, or client-side selection cannot widen access. Cross-venue identifiers must behave as not found (or another consistently non-disclosing denial).

## Minimum role model

- **Staff member:** read only their own profile basics, published shifts, and their own permitted work records.
- **Shift manager:** read operational staff/roster data for assigned venue(s), and manage roster records only where explicitly granted.
- **Venue administrator:** manage venue membership and role grants for that venue; cannot grant platform-wide authority.
- **HR-restricted:** separate permission for confidential employment records; not implied by manager or administrator roles.
- **Auditor/read-only:** narrowly scoped, time-bounded access to explicitly approved records; no mutation.

Role names are labels, not authorization checks. Enforce named permissions server-side and deny by default. Avoid broad wildcard grants.

## Lifecycle and provenance

Membership states: invited, active, suspended, offboarded. Only active membership may authenticate into venue operations. Offboarding revokes venue membership and associated sessions/tokens; it does not erase immutable operational provenance. Rehire requires a new explicit activation and review of grants.

Role-grant changes record actor, target principal, venue, permission set, effective timestamp, reason, and prior/new revision. Never let a user grant permissions to themselves or exceed the grantor's own delegation ceiling. Require a second authorized reviewer for HR-restricted grants before enabling them.

## Data minimization

Use synthetic staff fixtures only until authentication, authorization, tenant isolation, retention, and privacy controls are verified. Keep absence records to category/status and dates; do not store diagnoses in workforce operations. Keep pay/contract and other HR-restricted data in a separately authorized domain. Do not infer presence from scheduled shifts; presence requires an explicit approved kiosk punch event. No mobile punch, continuous location, productivity scoring, or camera-based employee monitoring.

## Required implementation gates

1. Resolve session principal and venue membership on the server for every request.
2. Apply permission checks at the service/domain boundary, not only in UI routing.
3. Include venue ID in every staff storage predicate and uniqueness constraint.
4. Test unauthenticated, inactive-membership, wrong-venue, insufficient-role, self-escalation, and revoked-session cases.
5. Audit access-grant mutations without logging secrets or unnecessary personal data.
6. Verify session revocation and CSRF/origin protections before any browser-facing write route.
7. Do not expose a public backend or load real staff records until these gates pass.

## Initial implementation boundary

The first executable increment should be a venue-scoped staff directory/profile read with synthetic fixtures and a server-derived principal/venue context. Shift scheduling and kiosk punches are separate domain operations; neither should be smuggled into profile writes. This repository snapshot did not expose a verified workforce API or source test suite during this milestone, so no implementation or test result is claimed here.

## Deferred

- Invitation delivery and credential recovery (mock-only until communication policy and auth are approved).
- Employee self-service profile edits with field-level allowlists.
- Shift/availability, station assignment, kiosk time events, breaks, corrections and manager approval.
- Belgian employment-law and GDPR review before payroll, absence handling, or privileged HR features.
