# HORECA deployment readiness review — 2026-12-14

## Decision

**Do not deploy. Keep the application offline/local.** This is a gate assessment, not a deployment attempt or a claim that the product is release-ready.

## Evidence inspected

- `develop/README.md` was fetched from the repository. It explicitly says the operational KPI slice is framework-neutral and does not expose a public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain follow-up work.
- The same README says historical sprint ZIP archives are not part of the repository initialization and must not be treated as recovered implementation.
- Issue [#4](https://github.com/kevsm92/horeca_app/issues/4) remains open. Its acceptance criteria require trustworthy source timestamps, explicit unavailable states, actual clock-in distinct from scheduled shifts, venue authorization and API/contract verification.
- The inspected `main` README is only the repository initialization baseline. No release integration or deployment evidence was established.

## Deployment gate assessment

| Gate | Evidence available in this review | Decision |
|---|---|---|
| Verified application/runtime source and reproducible build | No verified backend application entry point, dependency manifest or build/test workflow was located in the inspected paths | Not met |
| Authenticated backend and session lifecycle | README explicitly says no public HTTP endpoint; authentication remains follow-up | Not met |
| Server-derived venue isolation and RBAC | README explicitly lists venue resolution and RBAC as follow-up | Not met |
| CSRF, origin validation, throttling and session revocation | No verified implementation or test evidence inspected | Not met |
| Secret hygiene and safe configuration | No verified deployment configuration or secret scan evidence inspected | Not met |
| Relevant automated tests and CI | No test results or CI checks were verified in this review | Not met |
| Static demo isolation from APIs and real data | No independently verified static build artifact inspected | Not met |
| Hosting is genuinely free, non-metered, requires no card and has no credible surprise-bill path | No provider was verified against all these conditions | Not met |

Unknown is not a pass. No hosting provider, external account, credential, payment service, or billing setting was touched.

## Release-safe next dependencies

1. Recover and inspect the complete current `develop` source tree and its actual commit history; do not infer missing implementation from old reports or ZIP names.
2. Complete and test the Python-side authenticated session, server-derived venue context, role authorization and CSRF/origin defenses before exposing any backend route.
3. Verify the manager KPI/roster source contracts and distinguish absent sources from numeric zero; retain the kiosk-only attendance boundary.
4. Add reproducible CI/build instructions and run focused security, tenant-isolation and integration tests against synthetic data.
5. Only then assess a static fictional-data demo separately from backend hosting. Require documented evidence that the host is free, non-metered, card-free and cannot silently incur charges.

## Restrictions preserved

- €0 additional spend; no trials, subscriptions, paid/metered services or billing changes.
- No production customer/staff data, live payments, supplier orders, guest communications or activated integrations.
- No public FastAPI/backend exposure while security gates are unmet.
- `main` remains the reviewed stable branch; this artifact is committed to `develop` only.

## Scope and limitations

This review is limited to the reachable README, the open issue #4 description, and path probes for likely backend files. A path-probe 404 is not proof that the entire repository contains no source. No source code was modified, no tests were run, and no deployment was attempted.
