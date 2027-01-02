# Staff role-grant evaluation contract v1

Date: 2026-12-17
Target: `develop`
Status: implementation contract; not an HTTP endpoint or proof of enforcement
Scope: deterministic evaluation of venue-scoped capability grants for workforce self-service and manager operations.

## Decision function

Authorization input is the authenticated principal, server-resolved venue, requested capability, and one server-generated UTC instant. The evaluator returns ALLOW only when all of the following hold:

1. The principal's staff identity is ACTIVE.
2. The principal has an active membership in the resolved venue.
3. At least one grant matches the exact venue and capability.
4. The grant's effective interval contains the evaluation instant: `effective_from <= now` and (`expires_at IS NULL OR now < expires_at`).
5. The grant has not been revoked at or before the evaluation instant.
6. Any required resource ownership constraint is satisfied (for self-service, the resource employee ID equals the principal's employee ID).

Otherwise return DENY. Missing, malformed, ambiguous or unavailable authorization facts fail closed. Do not infer a venue from request-body fields, URL parameters or browser state.

## Interval and mutation semantics

- Use half-open intervals `[effective_from, expires_at)`; a grant expires exactly at `expires_at`.
- Store instants in UTC; preserve the venue IANA timezone only for human display and schedule interpretation.
- Reject expiry at or before effective-from, unknown capability names, cross-venue grant references and grants issued by an actor lacking the venue-scoped grant-management capability.
- Revocation is append-only: record grant ID, actor, server timestamp and reason code. Do not delete or rewrite the grant.
- A revocation or identity suspension must invalidate cached authorization and relevant sessions before the next protected operation. If invalidation cannot be confirmed, deny protected access.
- Reissuing access creates a new grant ID; never reactivate a revoked grant by editing its interval.

## Capability separation

| Capability | Intended scope | Explicit exclusion |
|---|---|---|
| `staff.profile.read_own` | Own minimal profile | Other employees' HR fields |
| `staff.schedule.read_own` | Own published shifts | Draft roster or colleague schedule |
| `staff.time.read_own` | Own permitted time summary | Punch mutation |
| `staff.correction.request_own` | Submit own correction request | Approve own correction |
| `staff.roster.read` | Venue manager roster | Cross-venue roster |
| `staff.roster.write` | Venue manager draft edits | Publish without separate publish capability |
| `staff.identity.manage` | Authorized venue manager lifecycle actions | Credentials or HR-sensitive data by default |
| `staff.hr.read_sensitive` | Separately approved HR role | Ordinary manager dashboard payloads |

Capabilities are server policy identifiers, not UI labels. This list is a proposed initial vocabulary and must be reconciled with the implemented permission registry before use.

## Required focused tests before route exposure

1. Active same-venue identity + matching active grant -> allow.
2. Same identity with a different venue in the request -> ignore client venue and authorize only against server-resolved venue.
3. Grant for another venue -> deny.
4. At `effective_from` -> allow; immediately before -> deny.
5. At `expires_at` -> deny.
6. Revoked grant -> deny even if its expiry is in the future.
7. Suspended or offboarded identity -> deny all new access; historical records remain readable only through separately authorized audit paths.
8. Missing membership, ambiguous venue, unavailable revocation state or malformed timestamps -> deny.
9. Self-service request for another employee's resource -> deny.
10. Manager roster read does not disclose HR-sensitive fields without the separate capability.
11. Revocation invalidates the relevant session/cache; simulated invalidation failure -> deny.
12. Grant mutation without manager capability, valid reason code or matching venue -> deny and leave state unchanged.

## Implementation boundary and release gates

Implement this as a pure Python policy function plus repository-backed lookup and unit tests before adding route decorators. Inject the evaluation instant in tests; production code must obtain it from the server clock. Keep database transactions around grant/revoke mutations and audit insertion. Do not place staff identity or HR data in logs.

This contract does not establish authentication, CSRF protection, session revocation, venue resolution, a working Python API, Belgian employment-law compliance, or production readiness. No real staff data, mobile punches, payroll processing, external communications, paid dependencies or deployment are authorized. All fixtures must be synthetic.
