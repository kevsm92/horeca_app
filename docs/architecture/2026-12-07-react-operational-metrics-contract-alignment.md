# React operational metrics contract alignment — 2026-12-07

## Scope
The latest develop tree contains `backend/manager_operational_metrics_wsgi.py`, a private, injected WSGI adapter for `GET /api/v1/manager/operational-metrics?range=day|week|month`. It creates no listener and is not deployment approval. The host still must provide verified sessions, CSRF/origin policy, secret handling, rate limits, tenant-scoped providers and safe deployment.

This frontend increment adds a pure parser for the exact v1 response envelope emitted by that adapter. It is not wired to fetch and does not claim live integration. The parser requires the expected venue identifier from trusted application context, exact range/version, venue timezone, generation timestamp, and the complete fixed KPI allowlist. Available values must be non-negative safe integers; unavailable values must remain null. Monetary values remain integer euro cents.

## Runtime boundary
React remains a client-rendered static SPA. Vite/Node remain build/test tooling only. The parser performs no I/O, persistence, authentication, authorization or venue selection. Do not activate it against a public endpoint until the Python host's session, CSRF/origin, permission and venue-isolation gates are verified. No JavaScript backend, proxy/BFF, database or polling was added.

## Verification
Focused Node tests are added but were not executed in this source-only GitHub edit. Full frontend tests and Vite production build remain release gates.
