# Roster station-role write integration contract v1

**Date:** 2027-01-01  
**Status:** implementation contract; no runtime behaviour or route is added  
**Scope:** enforce the existing station-role eligibility policy at manager roster draft-edit and publish boundaries.

## Why this increment is separate

The proposed pure policy in PR #23 evaluates one staff-to-station assignment. It does not itself protect a roster mutation. This contract defines where the policy must be applied so an otherwise valid role grant cannot be bypassed by editing or publishing a shift. It does not repeat the shift-swap decision idempotency contract in PR #24.

## Authoritative inputs

For every affected shift, the write service must load from trusted persistence, inside the existing venue-scoped write transaction:

- authenticated manager principal, active venue membership and explicit roster-write capability;
- the roster and shift identifiers, current revisions and persisted assignments;
- the authoritative station record and its configured `required_role_codes`;
- the staff member's active same-venue membership;
- current role grants and enabled permission-set versions;
- a server-generated timezone-aware evaluation instant.

Ignore client-supplied venue, role grants, membership status, station policy, actor identity and permission-set state. A station ID supplied by the client is only a selector; it must resolve to a station belonging to the principal's venue.

## Draft shift edit sequence

1. Authenticate and authorize the manager; resolve venue from the trusted principal.
2. Begin the existing roster transaction and load the roster/shift using that venue and exact expected revision.
3. Validate shift chronology, cross-midnight semantics, overlap/capacity rules and station existence using current persisted state.
4. For each resulting staff-to-station assignment (including unchanged assignments when the station or grant policy has changed), load trusted membership, grants and enabled permission-set versions.
5. Call `station_assignment_eligibility` with the server-resolved venue, staff, station, membership, grants and server time. Do not accept a client-supplied eligibility result.
6. If any required assignment is ineligible or any authoritative lookup fails, reject the whole edit. Do not partially update assignments or increment the roster revision.
7. On success, persist the complete draft change, increment the relevant revision and append the existing audit event atomically.

A station with no configured role requirement remains unrestricted by this policy helper. Do not invent skills, infer qualifications from job titles, or treat a role grant as a statutory certificate.

## Publish readiness sequence

Publishing must re-evaluate every assignment in the roster version being published. A successful draft preview is not a durable authorization decision: grants can expire, be revoked, or be disabled between edit and publish.

- Require the exact expected roster revision and current manager publish capability.
- Re-load stations, memberships and grants within the publish transaction.
- Apply the eligibility policy to all assigned staff/station pairs.
- Reject publication atomically if any assignment fails or source data is unavailable.
- Persist the published snapshot, revision and audit provenance together.
- Do not silently drop an ineligible assignment, substitute another employee, or publish a partial roster.

## Focused acceptance tests

1. A valid active matching role grant permits a draft assignment and publication.
2. A station without configured role requirements remains unrestricted by this helper.
3. Missing, revoked, expired or disabled-version grants reject both draft edit and publish.
4. Inactive or cross-venue membership, station, or grant rejects without leaking foreign-venue records.
5. A role grant revoked after draft save but before publish blocks publication.
6. A station policy changed after draft save is re-evaluated at publish.
7. A stale roster revision rejects without changing assignments, revision or audit count.
8. A failure on the second of multiple assignments rolls back the entire edit; no partial assignment is persisted.
9. A concurrent publish/edit race permits at most one operation at the expected revision.
10. Client-supplied venue, role codes, grant lists or eligibility flags cannot override trusted storage.
11. Unavailable membership/grant storage fails closed and is not reported as eligible.
12. The failure response contains only the minimum assignment reference needed by the authorized manager, not grant details or another venue's existence.

## Integration boundary and verification limitation

This contract is not an implementation, test report, certification or permission to expose an HTTP endpoint. At this run, the connected GitHub file reader could retrieve the develop README but returned 404 for candidate backend paths; the latest station-role helper is visible in open PR #23, not confirmed merged into develop. Therefore no backend storage/service implementation could be safely edited or executed from the verified source in this run.

Before coding, fetch the exact current develop source and reconcile the existing roster service/store names and transaction pattern. Then integrate the policy at the draft-edit and publish write boundaries with focused SQLite transaction tests. Keep HTTP exposure gated on authenticated sessions, CSRF/origin protection, server-derived venue context, explicit authorization, throttling and secret hygiene.

Synthetic data only. No employee scoring, disciplinary decisions, mobile punches, notifications, payroll actions, external services, deployment or additional spending.
