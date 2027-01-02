# Python API security boundary contract (pre-HTTP implementation)

**Status:** design contract only; no HTTP application or public route is verified in the inspected `develop` source.

## Non-negotiable request pipeline

Every future protected route must execute these checks in this order:

1. Validate the server-managed session and its expiry/revocation state. Reject absent, invalid, expired or revoked sessions with `401`.
2. Validate browser origin/CSRF protection for state-changing cookie-authenticated requests. Reject missing or untrusted origin/CSRF token with `403`. Safe methods must not mutate state.
3. Resolve the principal and active venue from trusted server-side session/membership data. Never accept a request-body, query-string or header venue identifier as the authorization scope.
4. Authorize the required role/capability for the specific operation. A valid session is not equivalent to manager permission.
5. Open storage through a repository/service that requires the resolved venue scope. Every read and write must include that scope in its predicates and uniqueness constraints.
6. Validate request schema and business invariants, then perform mutations transactionally. Apply optimistic revision checks to roster writes and return a conflict response without partial mutation.
7. Emit a minimal audit event for privileged mutations, including actor, venue, action, entity, revision and server timestamp; do not log session secrets or unnecessary personal data.

## Response contract

| Condition | HTTP status | Required behaviour |
|---|---:|---|
| No valid session | 401 | No protected data returned |
| CSRF/origin failure | 403 | No mutation |
| Authenticated but insufficient capability | 403 | No data beyond permitted error metadata |
| Resource outside active venue | 404 | Do not reveal cross-venue existence |
| Invalid payload/business rule | 422 | No partial mutation |
| Stale expected revision | 409 | Return current revision only within authorized venue |
| Unexpected storage/service failure | 500 | Generic response; no SQL, paths, secrets or stack trace |

## Minimum route-level negative tests

- Anonymous request cannot read KPI, roster or menu data.
- Expired and revoked sessions cannot read or mutate.
- Cookie-authenticated write without valid CSRF/origin proof cannot mutate.
- Staff role cannot read manager-only roster or change roster preferences.
- Client-supplied venue IDs in path, query, body and headers cannot override server-resolved venue.
- A manager from venue A cannot read, update or infer the existence of venue B's roster, menu or dashboard configuration.
- Concurrent writes with the same expected revision yield exactly one successful revision advance; the loser receives conflict and no partial changes.
- Validation and authorization failures leave persistent state and audit history unchanged.
- Logs and error responses contain no cookie, session identifier, password, token or full sensitive payload.

## HORECA-specific boundaries

- Operational statistics must preserve `unavailable` versus a verified zero. Scheduled shifts must never imply actual attendance.
- Sales totals must be sourced from verified completed/captured transactions, not order value; voids, refunds and reversals require explicit treatment.
- Roster writes are manager-only, venue-scoped, revision-checked and audited. Attendance remains kiosk-only; no mobile punch route is authorized.
- Menu reads expose only safe catalogue fields and server-authorized venue records.
- Payment, supplier, email, calendar and webhook adapters remain offline mocks. No route may trigger a real transaction, order or communication.
- HR/absence information is separately privileged and must not be included in general KPI responses.

## Current implementation evidence and blockers

The inspected `horeca_ops/operational_stats.py` is a framework-neutral aggregation function. It accepts a `venue_id` argument but has no HTTP principal or session boundary; callers must not treat that argument as proof of tenant authorization. The existing operational KPI tests cover unavailable-versus-zero, separate clock-in/scheduled counts, aware timestamps, stale data and integer-cent validation.

The inspected `tests/test_roster_store.py` describes offline SQLite revision, manager-role, venue-separation and overlap checks. The corresponding imported roster modules were not retrievable at the expected repository paths during this run, and no complete checkout or runnable test environment was available. Therefore these are source-level test assertions, not executed results.

## Release gate

Do not expose a public FastAPI or other Python HTTP backend until the actual framework/app is inspected and the entire request pipeline above is implemented and tested. This document does not establish that authentication, CSRF, tenant isolation, route authorization, secret hygiene or deployment readiness currently pass. Keep the system local/offline and use synthetic data only.
