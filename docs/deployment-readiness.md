# Deployment readiness decision — 2026-12-14

## Decision

**NO-GO for public deployment.** Keep the application local/offline. Do not publish a backend or expose an endpoint. This is a readiness decision, not a claim that the repository has passed a release audit.

## Evidence inspected

- Repository: `kevsm92/horeca_app`, target branch `develop`.
- `README.md` describes a development repository and explicitly says the operational-statistics prototype is framework-neutral, has no public HTTP endpoint, and leaves authentication, RBAC, venue resolution and live source adapters as release-gated work.
- `horeca_ops/operational_stats.py` is a pure aggregation function. It requires a caller-supplied venue identifier; it does not authenticate a caller, resolve a venue from a trusted session, or enforce authorization.
- `tests/test_operational_stats.py` covers metric semantics, timestamp validation, integer-cent validation, unavailable versus zero, and stale-source status. These are domain tests, not HTTP security or deployment tests.
- Attempts to fetch conventional API entry points (`app.py`, `horeca_api/app.py`, `horeca_api/auth.py`), dependency manifests (`pyproject.toml`, `requirements.txt`) and deployment/security docs returned 404 on `develop`. This is not proof no differently named files exist; the available evidence is insufficient to certify a deployable service.

## Mandatory gates before any public backend

1. **Authenticated identity:** verified login/session lifecycle, secure cookie attributes, revocation and expiry; no anonymous manager or staff data routes.
2. **CSRF and browser boundary:** origin/CSRF defenses appropriate to cookie authentication, restrictive CORS, and negative tests for cross-site requests.
3. **Server-derived tenant scope:** venue identity comes only from the authenticated principal's authorized memberships; reject client-selected venue scope and test cross-venue reads/writes.
4. **Route-level RBAC:** least-privilege manager/staff permissions on every route, including exports and configuration; deny by default.
5. **Secret hygiene:** no credentials in source, history, logs, fixtures or client bundles; documented rotation and safe configuration.
6. **Persistence and concurrency:** migrations, transaction boundaries, backup/restore and race-condition tests for mutable workflows.
7. **Operational safety:** bounded request sizes/rates, safe error handling, security headers, dependency review, audit logging without sensitive payloads, and incident/rollback procedure.
8. **Release verification:** reproducible build, complete focused security and regression suite, synthetic-data scan, and independent review. Main remains the stable integration branch.

A gate is not satisfied by a design note or a passing pure-domain unit test. Record concrete implementation and test evidence for each.

## Hosting and cost policy

No hosting provider was selected or activated. Do not create an account, enter a payment card, start a trial, configure billing, or deploy until a provider is independently verified to be genuinely free, non-metered, requires no card, and has no credible surprise-billing path. €0 additional spend remains mandatory. A static fictional-data demo is a separate option only after confirming it contains no API secrets, real data, or unsafe network calls and receiving the required deployment authorization.

## Current release blockers

- No verified authenticated Python HTTP application or public API entry point in the inspected evidence.
- No verified session/CSRF implementation or route authorization matrix.
- No verified server-side tenant resolver and negative HTTP integration tests.
- No verified production dependency manifest, deployment configuration, or hosting cost assurance.
- Operational KPI values remain domain-level aggregates; there is no verified live data adapter. Never label synthetic values as live.

## Next dependencies

1. Continue the manager roster/statistics work locally on `develop`; preserve unavailable/stale states and actual-versus-scheduled attendance semantics.
2. Implement and test the authenticated Python HTTP boundary before connecting manager data to it.
3. Add tenant/RBAC/CSRF negative integration tests before any public exposure.
4. Revisit hosting only after the security gates and zero-cost conditions are evidenced. Keep `main` unchanged until reviewed integration is warranted.
