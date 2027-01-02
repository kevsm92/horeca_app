# Deployment readiness decision — 2026-12-14

## Decision

**No deployment is authorized or evidenced by this review.** Keep the application offline/local. Do not publish a backend or a static demo in this increment.

This is a release-gate record, not a claim that a security audit or hosting-provider audit has passed.

## Verified repository evidence

- Repository: `kevsm92/horeca_app`.
- Reviewed development branch: `develop`.
- The current `develop/README.md` describes the `horeca_ops` operational KPI slice as framework-neutral and explicitly says it does not expose a public HTTP endpoint.
- That README says authentication, RBAC, venue resolution and live source adapters remain release-gated follow-up work.
- The reviewed `main/README.md` is the initialization baseline and does not document a deployable application or deployment approval.
- The repository README requires synthetic data, €0 spending, and safeguards before any unsafe deployment or collection of customer/staff data.

The above statements are limited to the files inspected in this review. No complete source tree, build manifest, test run, hosting terms, or security evidence was verified here.

## Hard blockers

1. **No public backend:** do not expose an HTTP application until authenticated sessions, server-derived venue context, route-level authorization, tenant-isolation negative tests, CSRF/origin defenses where cookie-authenticated, throttling, secret hygiene and relevant regression tests are verified.
2. **No hosting approval:** no provider has been verified here as genuinely free, non-metered, requiring no payment card, and lacking a credible automatic billing or overage path. Do not create an account or start a trial to investigate.
3. **No reproducible release evidence:** build/test commands, dependency lock state, migration/backup procedure, and clean-environment reproduction were not established by this review.
4. **No static-demo approval:** a static fictional-data demo may be considered only after its complete asset bundle is inspected for embedded secrets, API endpoints, source maps containing sensitive material, analytics/tracking, and unintended external requests. No such bundle was inspected.
5. **No production data:** use synthetic records only. No real guest, employee, supplier, payment or venue data may be introduced by this decision.

## Required evidence before reconsideration

- Identify the actual application entry points and deployment artifact from the latest `develop` tree.
- Run the documented focused tests and a clean reproducible build; record exact commands and outcomes.
- Verify authentication, RBAC, venue isolation and negative cross-tenant tests for every exposed route.
- Verify CSRF/browser-origin protections, session revocation, rate limits and secret scanning.
- Review dependency and migration safety, backup/restore, logging and retention.
- Independently review a provider's current pricing/terms for no-card, non-metered operation and credible billing safeguards; do not activate a trial.
- If only a static demo is proposed, inspect the exact built artifact and confirm fictional data, no backend calls, no tracking and no secrets.
- Obtain explicit deployment authorization after the evidence is complete. Keep `main` unchanged until reviewed integration is approved.

## Scope and limitations of this milestone

This increment records the deployment gate decision only. It does not modify runtime code, enable a service, create credentials, configure hosting, or claim that any security or release test passed. The operational KPI slice remains a local/framework-neutral prototype according to the inspected development README.

## Next dependency

The next release-readiness step is source-tree recovery and reproducible build/test verification on `develop`, followed by the API security gates. Until those are evidenced, deployment remains blocked.
