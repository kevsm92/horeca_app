# First-release checkpoint — 9 December 2026

Status: **not release-ready; local/offline development only**.

This checkpoint records only facts verified from the repository's `develop` README and the repository's documented branch policy. It is not a substitute for inspecting and testing the application source.

## Verified at this checkpoint

- The repository documents `main` as the reviewed integration baseline and `develop` as the hourly implementation branch.
- The `develop` README describes a framework-neutral `horeca_ops` operational KPI slice. It says the slice distinguishes explicit zero from unavailable source data and counts actual clock-in records separately from scheduled staff.
- The same README explicitly says this KPI slice does not expose a public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain release-gated.
- The `main` README does not contain the develop-only KPI status paragraph. No changes are made to `main`.

## Not verified / release blockers

The source files, dependency manifests, migrations, test suite, CI configuration, frontend integration, authentication/session implementation, CSRF controls, authorization rules, tenant isolation, secret handling, and deployment configuration were not inspectable from the repository file paths available in this run. Therefore:

- No application tests, build, type-check, migration check, secret scan or synthetic-data scan are claimed as run.
- No end-to-end React-to-Python API path is claimed as verified.
- No public backend or static demo is deployed or approved.
- No payment, supplier, messaging, or other live integration is activated.

## Required gates before any first release

1. Recover and inspect the complete current `develop` source tree and dependency lockfiles; establish reproducible local setup instructions.
2. Run the repository's actual focused tests and full test/build commands; record exact commands and results in CI.
3. Verify authenticated session handling, CSRF/origin defenses, server-derived venue scope, route-level RBAC, session revocation, throttling and secret hygiene with negative tests.
4. Verify data migrations, concurrency behavior, audit provenance and synthetic-only fixtures; ensure no production staff/customer data.
5. Verify the React SPA consumes only authenticated, versioned Python API contracts and represents unavailable/stale/empty data honestly.
6. Keep payments and integrations mocked. Do not expose a public backend unless every security gate passes.
7. Consider hosting only after independently verifying a genuinely free, non-metered plan requiring no payment card and presenting no credible surprise-billing path. Otherwise remain local/offline.

## Next implementation dependencies

- Restore source-tree visibility and establish a reproducible test baseline.
- Continue issue #4's manager dashboard/weekly roster work only against the verified Python domain/API implementation; keep scheduled shifts distinct from actual kiosk clock-ins.
- Complete secure Python menu-catalog API and React read integration before deferring table/seat API work.
- Carry forward the workforce foundations and food-safety/SOP evidence workflow; do not infer completion from roadmap dates.

Budget remains €0. All examples and test records must remain fictional.