# Venue staff access lifecycle — bounded domain increment

Date: 2026-12-22 (Europe/Brussels)
Status: design specification only; executable Python source was not reachable during this run.

## Scope

Define the minimum staff identity lifecycle needed before self-service login or roster mutation: invitation, activation, suspension, offboarding, and role-grant revocation. This is separate from shift scheduling and does not create authentication credentials.

## Identity and membership model

- A staff person has a stable internal identifier; venue membership is a separate record.
- Venue membership carries lifecycle state: `invited`, `active`, `suspended`, or `ended`.
- Role grants are venue-scoped, explicit, and independently revocable. Suggested initial roles: `staff`, `shift_lead`, `manager`, `owner`.
- A person may hold memberships at multiple venues; no membership or role is inherited across venues.
- Store only operationally necessary profile fields. Do not put absence diagnosis, payroll data, or sensitive HR notes in the identity record.

## State transition rules

| Transition | Required authority | Required effects |
|---|---|---|
| invited → active | Authorized venue manager/owner | Membership activation; credential enrollment is a separate authenticated flow |
| active → suspended | Authorized manager/owner | Deny new sessions and protected requests; revoke active sessions |
| active → ended | Authorized manager/owner | Revoke sessions and role grants; preserve attributable historical shift/audit references |
| suspended → active | Authorized manager/owner | Explicit reactivation; never silently restore old privileged grants |
| invited → ended | Authorized manager/owner | Cancel invitation state; no credential is created |

No self-service path may grant a privileged role. A staff member cannot change their own venue, role, or membership state.

## Authorization invariants

1. Resolve actor, venue membership, and role from trusted server-side session state.
2. Every membership and role-grant lookup is constrained by the resolved venue.
3. Suspension/offboarding is checked on every protected request, not only at login.
4. Session revocation takes effect immediately for subsequent requests.
5. Role changes are append-only audit events with actor, target membership, old/new role, timestamp, and reason code; avoid free-text sensitive details.
6. Cross-venue identifiers return a non-enumerating denial.
7. Historical records retain the staff identifier and display-safe historical attribution, but ended membership grants no current access.

## Minimal test cases for implementation

- Staff in venue A cannot read or mutate membership/roles in venue B.
- A staff-role actor cannot grant manager/owner roles, including to themselves.
- Suspending a member invalidates an already-issued session on the next request.
- Ending membership revokes all active sessions and all role grants.
- Reactivation does not silently reinstate previously revoked manager permissions.
- An ended member remains attributable on historical shifts but cannot read current roster data.
- Duplicate activation/end requests are idempotent and do not duplicate audit events.
- Missing actor, membership, or venue context fails closed.

## Implementation boundary and dependencies

The latest reachable `develop` README describes a framework-neutral operational KPI slice and says authentication, RBAC, venue resolution, and live adapters remain release-gated. The only reachable repository content beyond README in this run was an existing KPI contract document; expected Python source paths were not available. Therefore this increment is not wired into an application and no automated tests are claimed.

Before implementation, recover the actual Python package layout and verify its session and audit abstractions. Implement this state machine in the existing persistence layer, then add authenticated manager-only commands and revocation tests. Do not add a public endpoint or real employee data until session/CSRF, authorization, tenant isolation, and privacy gates are verified.

## Safeguards

Synthetic identities only. No external invitations, emails, SMS, payroll submissions, mobile punches, payments, deployment, paid services, or additional spending. This design does not authorize workplace monitoring or automated disciplinary action.
