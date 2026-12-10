# Staff membership lifecycle: onboarding and offboarding v1

Date: 2026-12-10
Target: `develop`
Status: design increment; implementation and HTTP exposure remain pending
Scope: one venue-membership lifecycle state machine. This does not add authentication, persistence, routes, or real staff data.

## State model

A staff profile and an authenticated principal are separate. A venue membership has:
- `pending`: created by an authorized venue manager; grants no access.
- `active`: explicitly activated by an authorized manager after the identity-to-membership link is verified.
- `inactive`: access revoked; historical attribution remains.

Allowed transitions:

| From | To | Actor / precondition |
|---|---|---|
| absent | pending | venue manager with `staff.membership.create` |
| pending | active | venue manager with `staff.membership.activate`; same server-resolved venue |
| pending | inactive | authorized manager cancels onboarding |
| active | inactive | authorized manager with `staff.membership.deactivate`; reason category required, no free-form sensitive narrative |
| inactive | pending | **not allowed on the same membership**; create a new membership revision after review |

No self-activation, implicit activation on first login, client-selected venue, or status change based solely on a roster shift.

## Command contract

Each lifecycle command must carry:
- opaque membership ID;
- expected membership revision (optimistic concurrency);
- idempotency key scoped to actor + venue + command;
- server-authenticated actor context (never request-body actor/venue IDs);
- reason category for deactivation/cancellation.

The server resolves venue membership from the authenticated principal and checks the capability against that venue. A stale revision returns conflict without mutation. Replayed idempotency keys return the original result and must not append a second lifecycle event.

## Atomicity and audit

A successful transition atomically:
1. validates current state, revision, actor capability and venue scope;
2. increments the membership revision;
3. appends one immutable lifecycle event;
4. on transition to `inactive`, revokes all sessions bound to that membership before any subsequent request can authorize.

Event fields: event ID, membership ID, venue ID, previous/new state, actor ID, UTC server timestamp, resulting revision, reason category where applicable, and correlation ID. Never record passwords, tokens, national identifiers, diagnosis, bank details, or raw authentication secrets. Do not silently rewrite prior events.

Offboarding does not delete historical shifts, punches, task evidence or audit provenance. Read access to historical records remains separately permissioned; inactive membership grants no interactive access.

## Minimal acceptance tests required before implementation is exposed

1. New membership starts pending and cannot authenticate or access staff resources.
2. Only a manager with the venue-scoped activation capability can activate.
3. Employee cannot activate self; a manager from Venue A cannot activate Venue B membership.
4. Deactivation revokes membership-bound sessions; the next request is denied.
5. Duplicate command with same idempotency key appends exactly one event.
6. Stale expected revision returns conflict and changes neither state nor audit log.
7. Inactive membership cannot be reactivated; re-onboarding creates a distinct membership revision/identity link.
8. Historical attribution survives deactivation, while profile/private fields remain protected by independent read permissions.
9. Audit event contains server time and actor provenance but no credentials or unnecessary personal data.

## Dependencies and non-goals

Before coding, inspect the actual Python HTTP/session implementation and persistence conventions on `develop`; no verified public-safe staff identity endpoint is asserted here. Reuse the existing Python runtime, not a Node service. Add the lifecycle aggregate and tests only after the transaction boundary and session-revocation hook are located.

No employee self-registration, external identity provider, password storage design, real staff import, HR/payroll fields, absence diagnosis, mobile punch flow, email/SMS, public deployment, or automatic employment decision is included. This state machine is an engineering contract, not a determination of Belgian employment-law or GDPR compliance.