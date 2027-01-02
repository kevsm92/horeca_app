# Staff identity lifecycle: onboarding and offboarding (v1)

Status: implementation-ready domain specification  
Date: 2026-12-11  
Target: `develop`  
Data policy: synthetic fixtures only; €0 incremental spend.

## Scope of this increment

Define the venue-scoped staff identity lifecycle that must exist before self-service access, role grants, shifts or HORECA Time can safely reference a worker. This is not a login implementation and does not create real employee records.

## Identity and lifecycle

A staff identity has an immutable internal ID, tenant/business ID, venue membership(s), display name for operational use, lifecycle state, created/updated server timestamps and an optimistic revision. Do not use email address, phone number or national identifier as the primary key.

States:

- `INVITED`: manager-created placeholder; cannot authenticate or appear as clocked in.
- `ACTIVE`: eligible for explicitly granted venue capabilities.
- `SUSPENDED`: temporarily blocked from authentication and new assignments; history retained.
- `OFFBOARDED`: access revoked; historical shifts, punches, reviews and audit references remain attributable.

Allowed transitions are explicit and manager-authorized: INVITED → ACTIVE; ACTIVE → SUSPENDED or OFFBOARDED; SUSPENDED → ACTIVE or OFFBOARDED. OFFBOARDED is terminal. Rehire creates a new employment/membership episode linked to the retained person reference; it does not reactivate old credentials or rewrite old history.

## Separation of concerns

- Person reference: minimal operational identity.
- Venue membership: venue-scoped lifecycle and effective dates.
- Capability grants: separate records with grantor, scope, effective interval and revocation provenance.
- Authentication credential: separate security record; never store raw passwords, PINs or reusable secrets in staff profile rows.
- Employment/HR records: separate privileged domain, not exposed by ordinary roster or manager dashboard reads.

A staff member may belong to more than one venue only through explicit memberships. Every query and mutation derives tenant and venue scope from the authenticated principal; client-supplied venue IDs are selectors to validate, never authority.

## Offboarding transaction

Offboarding must atomically:
1. change the membership state to OFFBOARDED and increment its revision;
2. revoke all active sessions and credentials for that membership;
3. revoke venue capability grants, including kiosk eligibility;
4. prevent new shifts, task assignments and kiosk punches;
5. retain immutable historical references and audit records;
6. append an audit event recording actor, server timestamp, reason code and affected membership.

If any required revocation fails, the transaction must roll back or leave the identity in a clearly blocked fail-closed state; never report successful offboarding while an active credential remains usable. Existing attendance history is not deleted or rewritten.

## Authorization and privacy rules

- Onboarding, activation, suspension, offboarding and role-grant changes require a manager capability scoped to the target venue.
- A manager cannot mutate another tenant's identity, even when guessing a valid ID.
- Staff self-service may read only their own explicitly permitted schedule/time records and submit correction requests; it cannot change identity state or grant roles.
- The roster projection exposes only operationally necessary fields (display name, role/station, shift and attendance state). No contact details, absence reasons, pay rates or health information.
- Absence records, if later added, store category/status and dates only; never diagnosis.
- Do not infer attendance from a scheduled shift. Offboarded or suspended members must never be shown as present solely because an old shift exists.

## Concurrency and audit invariants

All lifecycle mutations require an expected revision. A stale revision returns a conflict and makes no partial changes. Duplicate commands use an idempotency key scoped to tenant, venue, actor and operation. Audit events are append-only and include before/after state, actor, server timestamp, reason code and correlation ID; secrets and unnecessary personal data are excluded.

## Minimal acceptance tests for implementation

1. A venue manager can invite and activate a synthetic staff identity in their venue.
2. A manager from venue A cannot read or mutate a venue B identity.
3. Staff self-service cannot activate, suspend, offboard or grant capabilities.
4. Offboarding revokes sessions, credentials, kiosk eligibility and future assignment eligibility in one atomic operation.
5. Historical shifts and attendance remain queryable to appropriately authorized managers after offboarding.
6. Replaying an idempotent offboarding request creates no duplicate audit transition.
7. A stale revision cannot overwrite a concurrent lifecycle change.
8. Suspended/offboarded identities cannot authenticate, punch, receive new shifts or be assigned new tasks.
9. Roster output contains no privileged HR, contact or credential fields.
10. No real employee data, external communications, payroll submission or paid service is used.

## Dependencies and non-goals

Implementation depends on the verified Python persistence/API layer, authenticated principal and venue authorization boundary. Until those are verified, this specification must not be interpreted as permission to expose a public endpoint. Credential provisioning, Belgian employment-law workflows, payroll, Dimona, external notifications and production onboarding remain out of scope. HORECA Time remains a separate venue-bound kiosk domain; no mobile punch flow is introduced.

## Next implementation slice

Add the Python persistence model and transactional service for membership state transitions, then focused tests for revision conflicts, offboarding revocation and tenant isolation. Integrate it with roster eligibility only after the authenticated venue context is enforced.
