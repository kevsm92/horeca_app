# Workforce identity lifecycle (design increment)

Status: architecture specification; no staff identity endpoint or persistence is claimed by this document. All examples and future fixtures must be synthetic.

## Scope
Define the identity and lifecycle boundary for staff records before implementing self-service authentication. A staff profile is a venue-owned employment/workforce record, not an authentication credential. One person may have separate venue memberships; access in one venue must not imply access in another.

## Identity model

- `staff_member`: opaque stable ID, venue ID, display name, optional position metadata, lifecycle state (`invited`, `active`, `suspended`, `offboarded`), created/updated timestamps.
- `staff_credential`: separate security record keyed to the staff member; store only a password hash or external subject reference, never a plaintext password. Do not add credentials until the authentication design and session controls are verified.
- `staff_role_grant`: venue-scoped role, grantor, granted-at, optional expiry/revocation timestamp. Roles are grants, not user-editable profile fields.
- `staff_lifecycle_event`: append-only event with actor, subject, venue, event type, timestamp and reason code. Avoid free-text sensitive details.

## Invariants

1. Resolve venue membership and actor from the authenticated server-side principal; never accept a client-supplied venue as authority.
2. Every staff/profile/role lookup is constrained by the resolved venue. Cross-venue IDs return a non-disclosing not-found/forbidden result.
3. Only an authorized venue manager may invite, activate, suspend or offboard staff or grant/revoke roles. A staff member may read only their own permitted profile fields.
4. Offboarding revokes active sessions and future access; it does not erase historical shift/punch provenance. Retention and deletion must follow a separately approved policy.
5. Role changes and lifecycle transitions use optimistic revision checks and append an audit event in the same database transaction as the state change.
6. Suspension/offboarding must not silently delete shifts, punches, task evidence or compliance records; dependent records require explicit, auditable handling.
7. Do not store absence diagnoses, protected characteristics, continuous location, productivity scores or disciplinary conclusions in this identity model.

## Lifecycle transitions

- `invited -> active`: explicit acceptance/manager activation after identity proofing appropriate to the venue; never activate from a schedule entry alone.
- `active -> suspended`: manager-authorized, reason-coded, reversible; existing evidence remains intact.
- `active|suspended -> offboarded`: manager-authorized, terminal for access, with session revocation and an auditable effective timestamp.
- Invalid transitions are rejected. Re-joining should create a new membership or a separately audited reactivation policy; do not rewrite history.

## Minimal implementation sequence

1. Add SQLite schema and migration for `staff_member`, with venue foreign key, stable ID, constrained lifecycle state, revision and timestamps.
2. Add repository functions requiring an explicit trusted venue context; add tests proving identical staff IDs cannot be read or mutated across venues.
3. Add manager-authorized create/list operations only after the existing Python authentication and RBAC middleware are inspected and verified.
4. Add audited lifecycle transitions with compare-and-swap revision checks and atomic event writes.
5. Add credentials and self-service login only after session fixation, CSRF, revocation, rate limiting, password storage and account recovery controls are independently implemented and tested.

## Required focused tests before API exposure

- Venue A cannot enumerate, read, mutate, suspend or offboard Venue B staff.
- Staff principal cannot grant roles or read another staff member's private fields.
- Non-manager cannot create or change lifecycle state.
- Stale revision cannot overwrite a concurrent lifecycle update.
- Lifecycle event and state update commit or roll back together.
- Offboarding revokes sessions and does not cascade-delete shift/punch evidence.
- Invalid transitions and unknown IDs fail without leaking cross-venue existence.

## Privacy and operational constraints

Use fictional staff only. Keep the identity profile minimal and separate privileged HR/pay data. Staff must receive transparent notice of their stored profile and role grants and have a correction route. Retention periods, Belgian employment-law requirements, sector collective agreements and GDPR lawful basis must be validated for the actual venue before real data is enabled. No automated sanctions, wage deductions, employee scoring or mobile punching are in scope. Attendance remains kiosk-event based.

## Current integration boundary

The repository README describes the operational KPI slice as framework-neutral and explicitly says no public HTTP endpoint exists; authentication, RBAC and venue resolution remain release-gated. Therefore this design does not introduce an HTTP route, credentials, or public deployment. The next code increment must first inspect the actual `develop` tree and existing SQLite conventions, then implement the schema and repository layer with focused isolation tests.
