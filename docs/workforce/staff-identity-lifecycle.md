# Workforce identity lifecycle — bounded domain contract

Status: design increment, synthetic-data only. This document does not enable staff login or change production records.

## Scope

Define the venue-scoped staff identity lifecycle before implementing onboarding/offboarding or self-service authentication. A staff profile is an employment/workforce record, not an authentication credential. Authentication principals and venue memberships are separate records so disabling a login does not erase historical shift provenance.

## Records and invariants

- `StaffProfile`: opaque UUID, `venue_id`, display name, optional work contact reference, lifecycle status (`invited`, `active`, `suspended`, `offboarded`), created/updated timestamps and optimistic revision.
- `Principal`: opaque UUID, authentication subject, credential status and revocation timestamp. No password or token is stored in the profile.
- `VenueMembership`: principal, venue, status and grant revision. Every read/write resolves venue from the authenticated server-side membership; never from a client-supplied venue identifier.
- `RoleGrant`: membership, constrained role, scope, grantor and effective/revoked timestamps. Roles are allow-listed; grants are auditable and least-privilege.
- `LifecycleEvent`: append-only event ID, venue/profile IDs, event type, actor principal, timestamp, reason code and correlation ID. Corrections append a superseding event; they do not rewrite history.

A profile belongs to exactly one venue in this initial slice. Cross-venue employment requires separately authorized memberships and is not inferred from matching names or email addresses. Unique constraints must prevent duplicate active membership for the same principal and venue. Foreign keys and every query must enforce venue ownership.

## Lifecycle transitions

`invited -> active -> suspended -> active` and `active|suspended -> offboarded`. Re-invitation after offboarding creates a new profile or an explicitly reviewed reactivation event; it must not silently restore prior access. Offboarding atomically revokes venue membership and active sessions before returning success. Historical shifts, approved time records and audit provenance remain retained under a separately defined retention schedule; profile deletion is not the offboarding operation.

Invitation delivery is out of scope: no email, SMS or external communication. An invitation is an internal pending record only. Activation requires a separately verified authentication flow; an administrator cannot set a user's password or impersonate the user.

## Authorization boundary

- Venue manager: create/update workforce profiles and propose role grants only within the manager's authorized venue.
- Staff member: read only their own permitted profile and workforce records; no role-grant or lifecycle administration.
- HR-privileged role: access only separately classified HR fields, with explicit audit. This first increment stores no diagnosis, national identifier, bank details, payroll data or sensitive absence reason.
- System/operator: no implicit cross-tenant access. Support access, if ever introduced, requires time-bounded approval and audit.

All endpoints must derive actor and venue from a verified server session. Missing authentication is 401; authenticated but insufficient role is 403; cross-venue object references must not disclose existence (404). Validate lifecycle transition and expected revision inside one database transaction. Concurrent updates with stale revisions fail with 409 and leave the prior state unchanged.

## Privacy and operational safeguards

Use fictional fixtures only. Collect the minimum display and work-contact data needed for the workflow. Do not expose staff lists to customer/QR endpoints. Do not infer attendance from a scheduled shift. No mobile punch flow is introduced; attendance remains within the separately approved kiosk-only boundary. No employee scoring, surveillance, automatic sanctions or wage adjustments.

## Focused acceptance tests required before implementation is enabled

1. A manager can create an invited profile only in their own venue.
2. Staff cannot enumerate colleagues or read HR-restricted fields.
3. Venue A cannot read, update, suspend or offboard a Venue B profile, including by guessed UUID.
4. Unknown role grants and self-grant attempts are rejected.
5. Offboarding revokes membership/session atomically while preserving historical shift and audit references.
6. Two concurrent updates using one revision yield one success and one 409; no lost update.
7. Invalid lifecycle transitions and duplicate active membership fail without partial writes.
8. No invitation or customer/staff communication is emitted by tests.

## Implementation dependency

Before coding: inspect the latest Python package layout and existing principal/session/RBAC implementation on `develop`; reuse its framework and storage conventions. If no verified authenticated Python HTTP boundary exists, implement authentication and tenant isolation first rather than exposing these records through an unauthenticated route. Add migration, repository/service tests and route-level negative tests in the same feature slice. Keep public deployment disabled until the security gates are independently verified.
