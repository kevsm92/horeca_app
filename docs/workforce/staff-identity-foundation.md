# Staff identity foundation — 2026-12-10

Status: architecture increment only; executable implementation is blocked until the Python source tree and its existing persistence/authentication modules are available for inspection.

## Scope

Define the minimum venue-scoped staff identity and role-grant boundary needed before staff self-service login or roster writes. This does not add an HTTP route, authenticate a user, or authorize production access.

## Proposed records

- `staff_member`: opaque UUID, venue_id, display_name, employment_state (active | onboarding | suspended | offboarded), created_at, updated_at.
- `staff_login`: opaque UUID, staff_member_id, normalized_login, password_hash, credential_version, disabled_at, created_at. Unique normalized_login within the authentication namespace; never store plaintext passwords or reversible secrets.
- `staff_role_grant`: opaque UUID, staff_member_id, venue_id, role (staff | shift_lead | manager | owner), granted_by_actor_id, granted_at, revoked_at, reason_code.
- `staff_audit_event`: append-only event ID, venue_id, actor_id, subject_staff_id, action, occurred_at_utc, request_id, and minimal structured metadata. Do not copy credentials or health details into audit metadata.

The authoritative venue relationship is stored on the staff member and grant. A client-supplied venue identifier is never an authorization input.

## Required invariants

1. A staff member belongs to exactly one venue in this initial model. Cross-venue work requires a separately reviewed explicit membership model; do not infer it.
2. Every role grant must match the subject's venue. Grant/revoke operations require an authenticated manager/owner actor authorized for that same venue.
3. A staff self-service principal may read only its own permitted profile, shifts, punches and break records. It cannot grant roles, edit attendance history, or read another worker's HR records.
4. Offboarding disables login and revokes active grants in one transaction; historical shifts and audit provenance remain retained under an approved retention policy.
5. Password verification uses a modern adaptive password hash (Argon2id preferred; otherwise a vetted platform-supported equivalent), constant-time verification, generic login failure responses, rate limiting, and session revocation on credential disable/version change.
6. All timestamps are stored as UTC instants and rendered using the venue's configured IANA timezone. Ambiguous/nonexistent local times require explicit handling.
7. Absence records, if later added, contain category/status and dates only; no diagnosis. HR-restricted fields are separated from ordinary roster data.
8. No mobile clock punches are introduced. Attendance remains within the separately approved kiosk-only boundary.

## Transaction boundaries

- Onboarding: create staff member and initial grants atomically; login remains disabled until an authorized activation step.
- Role change: revoke prior grant and append new grant plus audit event in one transaction.
- Offboarding: disable login, revoke grants and append audit event atomically. A failed transaction changes none of these records.
- Authentication: resolve the login principal, then derive venue and effective roles from trusted server-side records on each authorization decision. Do not accept venue/role claims from browser payloads.

## Minimum implementation tests before exposure

- Same-venue manager can onboard; ordinary staff and cross-venue manager cannot.
- Cross-venue role grant and subject enumeration are denied.
- Staff A cannot read Staff B's profile or records, including by guessed UUID.
- Offboarding invalidates existing sessions and prevents new login.
- Duplicate normalized login is rejected without leaking whether an account exists in unauthenticated responses.
- Role revocation takes effect on the next authorization check.
- UTC storage and venue-timezone rendering cover DST transitions.
- Audit rows are append-only and contain no password, token, diagnosis or unnecessary personal data.

## Dependencies and release gate

The current verified develop README describes the operational KPI slice as framework-neutral and explicitly says no public HTTP endpoint exists; authentication, RBAC and venue resolution remain release-gated. The source files for the Python persistence/authentication implementation were not discoverable through the available repository file lookup in this run. Therefore this document must not be interpreted as implemented security. Before coding, inspect the actual Python package, migrations, session model and tests; reuse the existing framework/storage layer and add the invariants above as focused tests. No endpoint or deployment is approved by this specification.

Budget/data boundary: €0 additional spend; synthetic identities only; no external identity provider, email/SMS, real staff records, payroll export, or public service.
