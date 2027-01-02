# Workforce foundation: venue-scoped staff identity boundary

Status: design increment; not an enabled login or HTTP API.
Date: 2026-12-11

## Scope

Define the minimum identity and authorization boundary for fictional staff records before implementing employee self-service authentication. This document does not create accounts, credentials, sessions, or real worker records.

## Identity model

- A staff identity has an immutable internal identifier and lifecycle state: invited, active, suspended, or offboarded.
- A staff membership binds that identity to exactly one venue and carries venue-local role grants. A person working at multiple venues has separate memberships; authorization is evaluated against the selected, server-resolved venue membership.
- Display name and operational position are separate from identity and authorization. A job title never grants permissions.
- Authentication subject identifiers are opaque and are not email addresses. Email, if later needed for invitation or recovery, is contact data and must not be used as a tenant key.
- Offboarding revokes venue membership and outstanding sessions/tokens; historical shift and audit references remain attributable without retaining unnecessary contact data.

## Authorization invariants

1. Resolve venue scope from the authenticated server-side membership, never from a request-body or query-string venue identifier.
2. Deny by default. Every staff read/write requires an explicit permission check scoped to the resolved venue.
3. Managers may administer roster and operational assignments only within venues where they hold the corresponding grant.
4. Employees may read their own profile, shifts, recorded punches and correction requests; they cannot read another employee's HR data.
5. HR-sensitive absence details and future pay/rate data require separate privileged permissions and storage/query paths.
6. Scheduled shifts are not evidence of attendance. Presence requires a separately recorded, authorized kiosk punch event.
7. No mobile punch flow, continuous location tracking, productivity scoring, or automated disciplinary action is in scope.

## Lifecycle and audit

- Invitation acceptance must be single-use and expire; invitation secrets are stored only as hashes.
- Suspension/offboarding must revoke sessions and prevent new authorization immediately.
- Role changes, membership lifecycle changes, manager approvals and corrections append audit events with actor, venue, subject, timestamp and reason.
- Audit history is append-only at the application boundary; corrections are new events, not edits to prior evidence.
- Store only absence dates/status when required; do not collect diagnosis.
- Define retention and deletion rules per data category before production use.

## Required implementation gates

Before any staff HTTP endpoint is exposed:
- authenticated session with secure cookie settings and CSRF/origin protection for state-changing requests;
- server-derived venue membership and route-level permission checks;
- negative cross-venue and employee-to-peer access tests;
- session revocation on suspension/offboarding;
- invitation replay/expiry and credential-reset abuse tests;
- secret scanning and synthetic-only fixtures;
- employee-visible transparency, correction and appeal paths.

## Initial synthetic test matrix

| Case | Expected result |
|---|---|
| Active manager requests roster in own venue | Allow only with roster permission |
| Manager requests another venue by changing a supplied venue ID | Deny; supplied ID is not authoritative |
| Employee requests own shift | Allow |
| Employee requests another employee's shift or HR details | Deny |
| Suspended/offboarded membership uses an old session | Deny after revocation |
| Staff title says "Manager" but no manager grant exists | Deny manager operation |
| Scheduled shift exists without kiosk punch | Scheduled, not present |

## Dependencies and non-claims

The repository README describes operational KPI work as framework-neutral and explicitly says no public HTTP endpoint exists; authentication, RBAC, venue resolution and live adapters remain release-gated. This design therefore does not claim that login, staff persistence, API routes, session revocation, or these tests are implemented. The next code increment must first inspect and reuse the actual Python domain/storage framework, then implement membership authorization and its negative tests before any employee self-service route.
