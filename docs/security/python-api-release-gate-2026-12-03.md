# Python API security gate — 2026-12-03

Status: **design gate only; no HTTP API implementation verified**.

## Verified baseline

The current `develop` README describes the manager KPI slice as framework-neutral and explicitly says it does not expose a public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain release-gated. Repository code and automated tests were not recoverable through the available repository file/search interfaces in this run. This document therefore does not claim that any route, middleware, session store or test suite exists.

## Release-blocking invariants for the first Python API

1. **Authenticate before dispatch.** Every non-public route must require a validated server-side session or equivalent credential. Reject missing, expired, revoked and malformed credentials; never accept a venue identifier as proof of identity.
2. **Resolve tenant context server-side.** Derive the active venue from the authenticated principal's current membership. Ignore or reject client-supplied `venue_id` for authorization decisions. Verify membership on every request.
3. **Authorize the operation.** Apply deny-by-default role/permission checks per route and resource. A valid session is not equivalent to manager permission. Return a consistent 403 without leaking cross-venue resource existence.
4. **Constrain storage access.** Every SQL read/write must include the resolved venue scope. Use parameterized SQL and transaction boundaries. Do not expose raw database paths, SQL errors or internal identifiers in responses.
5. **Protect browser sessions.** If cookie authentication is selected, require Secure, HttpOnly and appropriate SameSite cookies; implement CSRF tokens and strict Origin/Referer validation for state-changing requests. Rotate session identifiers after authentication and revoke on logout.
6. **Bound inputs and outputs.** Validate schema, lengths, numeric ranges and content types; cap request sizes and pagination. Serialize explicit response DTOs, not database rows or secrets.
7. **Fail closed.** Missing membership, unavailable authorization state, database errors and malformed identity context must never fall back to a default venue or permissive mode.
8. **Keep the API private until all gates pass.** Local-only binding is the default. No public backend, production data, external integrations or deployment based on this design document alone.

## Minimum focused negative-test matrix

| Case | Expected result |
|---|---|
| No session / expired / revoked session | 401; no domain query |
| Authenticated user without manager permission | 403; no mutation |
| Client submits another venue ID | ignored or rejected; never changes resolved scope |
| Resource ID belongs to another venue | indistinguishable not-found/forbidden policy; no data leakage |
| Membership removed between requests | next request denied |
| Authorization store unavailable | fail closed; no domain operation |
| SQL-like strings in filters | treated as data; no query alteration |
| Oversized body / invalid JSON / wrong content type | 4xx; bounded processing |
| Cookie-authenticated mutation without CSRF token | rejected |
| Cross-origin mutation with untrusted Origin | rejected |
| Logout followed by replay of old session | 401 |
| Concurrent updates with stale revision | conflict; no lost update |

Tests must assert both response status and absence of forbidden side effects (no row read/write in the wrong tenant). Add positive tests for permitted manager reads/writes only after the actual identity and membership model is inspected.

## Menu API integration dependency

The first React/Python vertical slice remains food-and-drink catalog data, not tables. Before implementing `GET /api/v1/menu-items`, verify the actual Python framework, SQLite schema, membership model, and existing menu domain. The route must return stable item ID, food/drink category, name, integer-cent EUR price, availability and optional validated metadata, all scoped to the server-resolved venue. Seed data must be explicitly fictional. Do not add a route that bypasses authentication or tenant resolution merely to unblock the UI.

## Next implementation dependency

Recover and inspect the actual `develop` source tree and tests, then implement the smallest shared Python authentication + server-derived venue-context dependency against the existing framework. Add the first negative tests above before exposing any menu endpoint. Keep `main` unchanged pending reviewed integration.

## Operational constraints

€0 additional spend; no new accounts, credentials, paid/metered services, live payment providers, real transactions, guest/staff data, supplier orders or outbound communications. No deployment is authorized by this milestone.
