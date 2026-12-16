# Workforce foundation: staff identity boundary

**Status:** design increment; not an authentication or authorization implementation  
**Date:** 2026-12-16  
**Data policy:** fictional fixtures only; €0; no external communications

## Scope of this increment

Define the minimum venue-scoped staff identity contract needed before onboarding, shifts, kiosk attendance, and employee self-service can safely build on it. This document deliberately does not claim that the repository currently has a verified HTTP authentication layer or production-ready RBAC.

## Identity record

A staff identity is a venue-owned employment/workforce record, not a login credential.

Required fields:

- `staff_id`: stable opaque identifier, unique within the tenant namespace (globally unique UUIDs are acceptable).
- `venue_id`: immutable tenant owner, assigned by trusted server-side provisioning; never accepted from an ordinary employee request body.
- `display_name`: fictional or approved operational display name; do not use email as the display identifier.
- `employment_status`: `invited`, `active`, `suspended`, or `offboarded`.
- `created_at`, `updated_at`: timezone-aware UTC instants.
- `offboarded_at`: nullable timestamp; required when status is `offboarded`.

Login principal and credentials are separate objects. Passwords, recovery secrets, session tokens, and MFA secrets must never be fields on the staff profile or appear in roster/dashboard responses.

## Role grants

Represent authorization as a separate grant:

- `grant_id`, `venue_id`, `staff_id`, `role`, `granted_by`, `granted_at`, `revoked_at`.
- A grant is valid only when its venue matches both the authenticated principal's server-resolved venue and the target staff record's venue.
- Revocation is append-only; do not overwrite the grant history.
- Roles are allowlisted and least-privilege. Suggested initial roles: `owner`, `manager`, `supervisor`, `staff`. A role name alone is not proof of permission: each route/action must enforce an explicit capability.
- Employee self-service reads are limited to the authenticated employee's own records. Manager roster access requires a manager capability scoped to the same venue.

## Lifecycle invariants

1. A staff ID cannot be reassigned to another venue.
2. An offboarded or suspended identity cannot authenticate or receive new role grants.
3. Offboarding revokes active sessions and grants through an auditable workflow; preserve historical shift/punch provenance subject to an approved retention policy.
4. Ordinary employee endpoints cannot create or change their own venue, status, role grants, or another employee's identity.
5. Every mutation records actor, target, venue, timestamp, action, and a minimal before/after change summary. Never put credentials or sensitive HR notes in audit payloads.
6. Do not store absence diagnoses, inferred health, productivity scores, or surveillance-derived attributes in this identity model.

## Minimum acceptance tests before exposing an API

- Cross-venue staff lookup, mutation, and role-grant attempts are denied.
- Employee A cannot read or modify Employee B, even within the same venue, except explicitly authorized manager actions.
- Client-supplied `venue_id` is ignored/rejected; tenant scope comes from the authenticated server context.
- Suspended/offboarded identities cannot establish sessions; revocation invalidates existing sessions.
- Revoked grants cease authorizing requests, while audit history remains.
- Naive timestamps, unknown statuses/roles, mismatched staff/grant venue IDs, and duplicate identifiers are rejected.
- Error responses do not disclose whether another venue's staff ID exists.

## Integration order and release gates

1. Verify the existing Python HTTP framework and session/auth implementation before adding routes. Do not introduce Node/Express or an unauthenticated public endpoint.
2. Add persistence and migrations with tenant-scoped uniqueness/foreign keys and transactional grant revocation.
3. Add authenticated self-service and manager routes with server-derived venue context and capability checks.
4. Add focused negative tenant/RBAC/lifecycle tests before connecting the React employee portal or roster editor.
5. Use synthetic fixtures only. No real worker data, mobile punches, payroll export, external notifications, or deployment in this increment.

## Explicit non-goals

This is not a legal determination of Belgian employment compliance, a credential system, a staff monitoring feature, or proof of a functioning API. Attendance remains kiosk-only under the existing product boundary. Employee corrections and appeals must be supported before any consequential time/pay workflow is enabled.
