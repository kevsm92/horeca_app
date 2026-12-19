# Deployment readiness gate — 2026-12-08

Status: **NO DEPLOYMENT AUTHORIZED**. This is a gate record, not a claim that a host or application has been deployed.

## Evidence inspected

- Repository: `kevsm92/horeca_app`
- Target branch: `develop`
- Verified branch file: `README.md` (retrieved from `develop`; blob `6f0d366cc723103361d4e4890a560784d560f726`)
- The README describes the manager operational KPI slice as framework-neutral and explicitly says it does not expose a public HTTP endpoint.
- The README identifies authentication, RBAC, venue resolution and live source adapters as release-gated follow-up work.
- The repository README also requires €0 spend, synthetic data and no unsafe deployment.

This checkout/runtime did not expose a verifiable source tree, runnable environment, branch-head SHA, CI run, or host terms. No claim is made that implementation tests were run in this milestone.

## Hard deployment gates

A deployment review must collect affirmative, reproducible evidence for every applicable item below. Unknown means **blocked**, not passed.

| Gate | Required evidence | Current result |
|---|---|---|
| Hosting cost | Published plan terms proving €0, non-metered usage, no card, no automatic upgrade and no credible surprise-bill path | BLOCKED — no provider/terms verified |
| Backend exposure | No public Python API until all security gates pass | BLOCKED — README says no public HTTP endpoint; no deployable backend verified |
| Authentication | Secure session lifecycle, login/logout, revocation and secure cookie configuration | NOT VERIFIED |
| Authorization | Route-level role checks and deny-by-default behavior | NOT VERIFIED |
| Tenant isolation | Server-derived venue context; cross-venue negative tests for every data path | NOT VERIFIED |
| CSRF/origin defense | CSRF protection for cookie-authenticated mutations and hostile-origin tests | NOT VERIFIED |
| Secret hygiene | No credentials in source, history, logs, build artifacts or client bundles | NOT VERIFIED |
| Data safety | Synthetic-only fixtures; no production guest/staff data | POLICY REQUIRED; repository runtime not audited |
| CI and reproducibility | Exact dependency lock, clean install, deterministic test command and passing CI tied to candidate SHA | NOT VERIFIED |
| Operational controls | Backup/restore, logging minimization, incident response and rollback plan | NOT VERIFIED |

## Decision and permitted work

- Keep the application offline/local. Do not publish a FastAPI/Python backend or connect a public frontend to it.
- Do not create a hosting account, enter payment details, enable a trial, or activate a metered service.
- A static fictional-data demonstration may be considered later only after its build is inspected to prove it contains no API secrets, real data, hidden network calls or unsafe links. No static demo was built in this milestone.
- Payment, supplier, calendar, email and other integrations remain mocked.
- Reassess only against a specific candidate commit and provider's current written terms; re-run the security and cost gates rather than relying on this dated assessment.

## Next dependencies

1. Obtain and inspect the complete current `develop` source tree and exact branch-head SHA.
2. Finish authenticated Python API/session, CSRF, route RBAC and server-derived venue isolation with negative tests before any backend exposure.
3. Produce a reproducible CI result and secret/synthetic-data scan tied to that SHA.
4. Only then evaluate a specific hosting plan against the cost gate; absent conclusive evidence, remain offline.

Main remains the stable integration branch and is not modified by this record.
