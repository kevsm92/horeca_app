# 2026-12-06 — Manager metrics integration failure contract

Status: design/QA artifact only. This document does not claim that a live integration or an automated test run occurred.

## Scope

Exercise the existing private WSGI adapter at `GET /api/v1/manager/operational-metrics` with injected session and metrics providers. The adapter has no listener and must remain offline/private until the application supplies independently verified session, CSRF/origin, secret-management, and deployment controls.

## Recovery contract

| Boundary | Injected condition | Required HTTP result | Required invariant |
|---|---|---:|---|
| Session resolver | raises an exception | 503 `session_unavailable` | Metrics loader is never called |
| Session resolver | no authenticated principal | 401 `unauthorized` | No tenant data is read |
| Permission gate | manager/owner lacks explicit `manager:operational_metrics:read` | 403 `forbidden` | Role alone is insufficient |
| Trusted tenant | venue absent/blank in resolved principal | 401 `trusted_venue_required` | Request headers/query never select venue |
| Query parser | unknown, repeated or excessive query fields | 400 `invalid_filter` | No provider call |
| Metrics loader | raises `PermissionError` | 403 `forbidden` | No metric payload leaks |
| Metrics loader | returns wrong type or another venue's snapshot | 503 `metrics_unavailable` | Cross-tenant snapshot is never serialized |
| Metrics loader | source is unavailable | 200 with explicit unavailable metric state | Null remains null; never coerce to zero |
| Metrics loader | unexpected infrastructure exception | 503 generic service failure | Do not expose exception text, traceback or secrets |

## Identified implementation follow-up

The current adapter explicitly maps `PermissionError`, `TypeError`, and `ValueError` from the metrics loader, but an unexpected provider exception is not visibly normalized by the inspected implementation. Before integration, add a final fail-closed exception boundary around provider access and a focused regression test proving that:

1. an unexpected exception produces a generic 503 response;
2. its message and traceback are absent from the response;
3. the metrics response is not partially emitted;
4. a later healthy request can still return a valid response.

Do not mask process-control exceptions such as `KeyboardInterrupt` or `SystemExit`; catch ordinary `Exception` only at the provider boundary.

## Integration gates

- Inject only a server-authenticated principal; never trust a client-supplied venue identifier.
- Verify provider-side tenant filtering independently of the adapter's returned `venue_id` check.
- Preserve metric source and timezone-aware `as_of` provenance; distinguish unavailable, stale, and available values.
- Keep response caching disabled for staff/venue operational metrics.
- Exercise the adapter with synthetic fixtures only. No real staff records, public listener, mobile punches, or external notifications.
- Run the focused Python test module and the repository's full applicable test command in a checked-out environment before claiming QA completion.
- Keep `main` unchanged; any subsequent implementation belongs on `develop` and must pass those tests before commit.

## Current outcome

The existing adapter and its focused tests were inspected on `develop`. The current test file covers authentication, role/permission, trusted venue, query validation, unavailable values, resolver failure, and cross-venue result rejection. This run adds the missing provider-exception recovery case to the backlog; it does not claim that case is implemented or tested.
