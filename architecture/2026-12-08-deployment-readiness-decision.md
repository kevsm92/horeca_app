# 2026-12-08 — Deployment readiness decision

## Decision

**Do not deploy this release, publicly expose the Python backend, or publish a demo in this increment.** Keep the application offline/private and synthetic-data-only. This is a bounded deployment-gate assessment, not a hosting-provider endorsement or a claim that deployment was attempted.

## Verified repository evidence

Inspected the current `develop` branch artifacts:

- `backend/manager_operational_metrics_wsgi.py` is a private WSGI adapter factory. It starts no server and relies on host-injected session resolution and venue-scoped metric loading.
- The adapter enforces a server-derived venue, manager/owner role, an explicit least-privilege permission, read-only GET, strict range filters, and a cross-venue result check. It maps selected provider failures to safe responses.
- Its provider boundary currently catches `PermissionError`, `TypeError`, and `ValueError`, but does not yet catch an unexpected ordinary `Exception` from the metrics loader. The 2026-12-06 CI gate record already flags this as an outstanding issue.
- `backend/migrations/2026-12-04_browser_sessions.sql` is explicitly a design migration and is not wired to HTTP. It defines token-digest storage and append-only session events, but does not itself prove a working login/session lifecycle, CSRF validation, rotation, expiry enforcement, or revocation in a running application.
- The 2026-12-07 manager-dashboard privacy contract requires authenticated manager access, server-derived tenant scope, route-level authorization, CSRF/origin protection for cookie sessions, secret hygiene, access logging, retention execution, and negative tests before public API exposure.
- The 2026-12-06 CI execution-gate record reports no Actions run evidence for its inspected head and explicitly makes no test claim.

These are material release blockers. A private WSGI factory plus a schema migration is not a production-ready authenticated application.

## Hosting and cost gate

No hosting account, credentials, billing setting, payment method, subscription, trial, or deployment was created or changed. No provider is approved by this assessment.

A hosting option may only be reconsidered after independently verifying all of the following from current official terms and account configuration:

1. A genuinely $0 plan with no card requirement, no automatic paid upgrade, no billable overage, and no metered resource that can create a charge.
2. Explicit limits and behaviour at quota exhaustion; the safe outcome must be suspension or rejection, not paid continuation.
3. No paid add-ons, build minutes, bandwidth, storage, egress, logs, functions, database, or custom-domain dependency introduced by the proposed deployment.
4. A static-only artifact if any public demo is considered; no API origin, secrets, staff/customer records, writable storage, or external integrations.
5. The public artifact contains only invented data and cannot be mistaken for a live restaurant system.

The current evidence does not establish a provider satisfying all of these conditions. Therefore no host is selected.

## Release blockers and required evidence

| Gate | Current evidence | Required before reconsideration |
|---|---|---|
| Session lifecycle | Migration design only; not wired to HTTP | Implement and test login/logout, rotation, idle + absolute expiry, revocation and secure cookie attributes |
| CSRF / browser origin | Not verified end-to-end | Origin and CSRF validation tests for cookie-authenticated state-changing routes |
| Route authorization | Partial read-only adapter checks | Inventory every route; prove deny-by-default and least privilege |
| Tenant isolation | Adapter derives venue from injected principal and checks returned venue | Negative tests across all persistence and API paths, including forged browser venue values |
| Error containment | Unexpected loader exception not caught by adapter | Generic ordinary-exception boundary, redaction, no partial response, recovery test |
| Secrets | No deployment secret inventory verified | Scan repository and build artifacts; rotate/remove any exposed secret before release |
| CI / reproducibility | Prior gate record has no Actions evidence | Reproducible checked-out test run and successful branch checks |
| Data protection | Synthetic/offline privacy contract only | Retention/deletion execution, access logging, venue-specific GDPR review and employee transparency |
| Cost / host | No provider independently verified | Official current terms and no-card/no-overage/no-auto-upgrade evidence |

## Next bounded dependencies

1. Close the unexpected metrics-loader exception boundary and add focused redaction/recovery tests in a checked-out Python environment.
2. Verify the complete session and CSRF implementation, not just the migration schema.
3. Run focused and repository-level tests, secret/synthetic-data checks, and inspect successful CI evidence on `develop`.
4. Only then assess a static synthetic demo separately from any backend deployment, and only if a no-card, non-metered, no-surprise-billing host is independently verified.

## Safety and verification statement

No tests were run in this documentation-only increment. No deployment, hosting account, external service, live payment, customer communication, supplier order, or production-data operation occurred. This document is an internal readiness decision, not a security certification, GDPR opinion, or deployment approval. `main` remains the reviewed integration branch and was not modified.
