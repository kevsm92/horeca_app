# Staff identity lifecycle contract

Status: design contract; not an enabled API or verified implementation.

## Scope

Define the next workforce increment after venue-scoped staff identity and role-grant foundations. This contract covers onboarding, activation, suspension and offboarding. It does not implement authentication, payroll, scheduling, attendance capture or HR case management.

All examples and fixtures must use fictional identities.

## State model

A staff membership is scoped to exactly one venue and has one lifecycle state:

- `invited`: a manager has created a pending membership; no staff session is possible.
- `active`: an accepted membership may authenticate, subject to a separate valid credential/session and current role grants.
- `suspended`: authentication and all venue operations are denied; history is retained according to the venue retention policy.
- `offboarded`: terminal for this membership; authentication and grants are denied, while required operational/audit references remain intact.

Allowed transitions:

| From | To | Actor / condition |
|---|---|---|
| invited | active | authorized venue manager after invitation acceptance |
| invited | offboarded | authorized venue manager |
| active | suspended | authorized manager; reason code required, no free-form sensitive narrative |
| suspended | active | authorized manager after review |
| active | offboarded | authorized manager with explicit confirmation |
| suspended | offboarded | authorized manager with explicit confirmation |

No transition may be inferred from a shift, punch, task, camera event or lack of activity. Re-creating an offboarded membership must create a new membership identifier; historical records must not be reattached silently.

## Invariants

1. Every membership, transition and grant is bound to a server-resolved venue. A client-supplied venue identifier is never an authorization input.
2. Only a manager permission dedicated to staff administration may change lifecycle state. A staff member may view only their own permitted profile fields.
3. State changes are atomic with revocation of active sessions and effective role grants. If revocation cannot be committed, the transition fails closed.
4. Requests carry an expected membership revision. Stale revisions return a conflict and do not overwrite newer state.
5. Every successful transition appends an audit event containing membership ID, venue ID, actor ID, prior/new state, timestamp with timezone, revision and a constrained reason code. Audit history is append-only.
6. Offboarding never deletes shifts, time events, approvals or audit provenance needed for lawful operational records. Retention and erasure must be handled by a separately approved policy.
7. No absence diagnosis, inferred performance score, disciplinary penalty or employee surveillance data is part of this lifecycle contract.

## Transaction boundary

Within one database transaction: authorize actor against the resolved venue; compare expected revision; validate transition; update state and increment revision; revoke venue membership sessions and grants; append audit event. Any failure rolls back the complete transition. Session validation must re-check current membership state, not trust a stale role claim embedded in a long-lived token.

## Minimal acceptance tests before implementation is enabled

- Cross-venue manager cannot read or transition another venue's membership.
- Non-manager and staff self-service callers cannot change lifecycle state.
- Suspended and offboarded memberships cannot establish a session or use an existing session.
- A failed session/grant revocation rolls back the state change.
- A stale expected revision returns conflict without mutation.
- Concurrent transitions serialize; only one update against a given revision succeeds.
- Invalid transitions are rejected and create no success audit event.
- Successful transitions append exactly one audit event; previous audit events remain unchanged.
- Offboarding retains referenced operational history and does not transfer it to a new membership.
- Fixtures contain no real personal data or credentials.

## Not yet authorized

This document does not establish a legal basis or retention period, and does not enable production HR processing. Before real staff data is used, validate Belgian employment obligations, applicable sector collective agreements, GDPR transparency/access/retention, employee correction rights and venue-specific work rules. No automatic sanction, wage deduction or diagnosis collection is permitted.

## Implementation dependency

Implement only after the actual develop source, persistence layer, authentication/session revocation mechanism and role-grant code have been recovered and reviewed. Add the contract tests alongside the implementation; do not expose an unauthenticated HTTP endpoint.
