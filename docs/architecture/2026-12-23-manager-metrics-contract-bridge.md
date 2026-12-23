# Manager metrics frontend integration boundary — 23 December 2026

## Scope

This review compares the current React manager dashboard contracts with the checked-in private Python WSGI adapter. It does not enable networking, mount an HTTP route, or change Python services.

## Verified source contracts

The Python adapter is `backend/manager_operational_metrics_wsgi.py`. It is a WSGI callable factory (`make_app`), not a listener or proof of deployment. Its proposed route is:

`GET /api/v1/manager/operational-metrics?range=day|week|month`

The host must inject a trusted session resolver and venue-scoped metrics loader. Venue identity is derived from the authenticated principal. The adapter checks manager/owner role plus `manager:operational_metrics:read`, rejects a mismatched venue result, and returns no-store JSON. It can return 401, 403, 400, 404, 405 or 503 depending on the request and host dependencies.

The successful response has `version: "1"`, `venue.id`, `range`, `timezone`, `generated_at`, and eight KPI records. Each KPI record currently has `value`, `status` (`available` or `unavailable`), `source`, and `as_of`.

The React repository has two distinct parsers:
- `frontend/src/operationalMetricsContract.js` validates that WSGI response shape, including an expected venue ID supplied by trusted application context and the selected range.
- `frontend/src/managerMetricEnvelope.js` validates a different observation envelope: one `metric_key`, `state`, `unit`, `observed_at`, `generated_at`, `source_as_of`, `venue_timezone`, `reason_code`, and `provenance`.

These are **not interchangeable schemas**. The WSGI response cannot be passed directly to `parseManagerMetricEnvelope`; it has no `metric_key`, `state`, `unit`, `observed_at`, `reason_code`, or per-metric `provenance`. Do not wire one parser to the other's payload or silently rename fields in the browser.

## Required frontend integration decision

For the existing WSGI route, use `parseOperationalMetrics` as the response validator once the route is mounted in a verified Python host. Keep the expected venue ID sourced from trusted authenticated application context, never a user-editable field, URL parameter, or response-only assumption. The parser's venue comparison is a client-side consistency check, not tenant authorization.

Map only the adapter's explicit `available` and `unavailable` states into the dashboard. Preserve `value: 0` as a valid available observation. Do not infer `empty`, `stale`, or per-metric `forbidden` from the current payload: those states are not represented in this WSGI schema. HTTP 401/403/503 should be handled as request-level authentication, authorization, or service errors, not fabricated KPI values.

Do not infer units solely from KPI names in presentation code. The current payload does not include per-KPI unit metadata. Before rendering amounts or counts, document/verify the Python domain contract for each KPI; in particular `captured_sales_cents` is a money amount in cents and is not interchangeable with accepted order value. Actual clocked-in staff must come from the attendance source, never from scheduled shifts.

## Runtime and security boundary

React remains a client-rendered static SPA. Vite/npm/Node are build and test tooling only. The Python application remains the sole runtime API and persistence owner. No Node API, proxy/BFF, second database, polling loop, deployment, or public endpoint is introduced by this document.

Before activation, the Python application owner must verify the actual WSGI host/mount, session resolver, CSRF/origin policy where applicable, CORS policy if cross-origin, authenticated venue derivation, permission grants, loader provenance, and concurrency/consistency of source records. Never send a venue selector from the browser as authority. Keep writes and roster publication disabled until their Python authorization, revision, audit and persistence contracts are verified.

## Verification status

This is a source-contract comparison only. No local frontend build, test suite, live HTTP request, authenticated integration, or deployment was performed as part of this review. Existing parser tests should continue to run in the frontend test suite; a later integration increment must add adapter tests for the actual mounted Python response and request-level 401/403/503 handling without pretending that this WSGI factory is already deployed.
