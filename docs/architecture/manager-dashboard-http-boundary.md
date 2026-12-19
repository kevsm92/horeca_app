# Manager dashboard HTTP boundary (proposal)

Status: **architecture contract only**. The current `develop` README describes the operational KPI slice as framework-neutral and explicitly says no public HTTP endpoint exists. This document does not claim that an API, authentication middleware, or roster write path has been implemented.

## Scope

Define the minimum safe boundary for exposing the existing manager operational-statistics read model and, later, the weekly roster. Python remains the server implementation. No React changes, live source adapters, public deployment, or staff-data migration are included in this increment.

## Request context

Every protected request must resolve a server-authenticated principal before application logic runs. Middleware constructs an immutable request context:

- `principal_id`: authenticated internal identity;
- `venue_id`: selected venue resolved and authorized by the server from the principal's grants (never trusted from query/body/header input);
- `permissions`: server-loaded, venue-scoped grants;
- `request_id`: opaque correlation identifier.

A client-supplied venue identifier may be used only as a selection hint. It must be checked against the principal's active venue grants before context construction. Missing authentication returns 401; authenticated but insufficient permission or venue grant returns 403. Do not reveal whether another venue or its records exist.

## Read contract

Proposed versioned route: `GET /api/v1/manager/operational-summary`.

- Requires `manager.dashboard.read` in the resolved venue.
- Accepts bounded `from` and `to` instants (ISO 8601 with offset); reject invalid ranges and enforce a documented maximum window.
- Response includes `venue_timezone`, `period_start`, `period_end`, `generated_at`, and per-metric source status.
- Each metric is represented as `{ value, unit, status, as_of, source }`; `status` is one of `available`, `unavailable`, or `stale`. An actual zero is `value: 0, status: available`; missing source data is `value: null, status: unavailable`. Never synthesize live-looking figures.
- Count people actually present only from verified clock-in events. Scheduled shifts are a separate metric and must not imply attendance.
- If a source is absent, return an explicit unavailable state rather than a fabricated zero. Do not expose personal or payroll fields in aggregate dashboard responses.

## Weekly roster boundary (subsequent increment)

Roster reads require `roster.read`; create/edit/publish require distinct grants such as `roster.write` and `roster.publish`. Every mutation must carry an expected server revision. A stale revision returns 409 with the current revision, without applying any part of the mutation. Publication is an auditable state transition, not a client-side flag. Kiosk-only clock events remain outside this manager roster API; no mobile punch endpoint is introduced.

## Storage and failure rules

- Every query is parameterized and explicitly constrained by the server-resolved `venue_id`.
- Never accept a database path, SQL fragment, tenant identifier, or permission list from the client.
- Use a transaction for multi-row roster mutations and revision increments.
- Fail closed if identity, venue grant, permission, or source provenance cannot be resolved.
- Log request ID, principal, venue, action, outcome, and timestamp; do not log session secrets or unnecessary staff details.
- Return generic client errors; keep stack traces and database details server-side.

## Minimum acceptance tests before exposing routes

1. Unauthenticated request is rejected.
2. Authenticated principal without dashboard permission is rejected.
3. Venue A principal cannot read venue B by changing query, path, or header values.
4. Zero-valued available metric differs from unavailable metric.
5. Scheduled shifts never increase actual-present count without a clock-in event.
6. Invalid/reversed/oversized time windows are rejected.
7. Roster mutation with an obsolete revision returns 409 and leaves data unchanged.
8. Aggregate response contains no employee health, wage, or other privileged HR fields.

## Release gate

This contract is not permission to expose an endpoint. Before any HTTP route is reachable, implement and test authentication/session handling, CSRF protections for browser mutations, venue isolation, route-level authorization, secret hygiene, error handling, and the acceptance tests above. Keep the application local/offline until those gates and the deployment cost/safety review are independently verified. All examples and future fixtures must use synthetic records.
