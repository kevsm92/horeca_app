# HORECA first-release checkpoint — 2026-12-15

## Scope of this checkpoint

This is a repository-evidence checkpoint, not a release approval. It records only facts verified from the accessible GitHub artifacts during this review.

## Verified evidence

- Repository: `kevsm92/horeca_app`.
- Working destination: `develop`; `main` remains the stable integration branch.
- The accessible `develop/README.md` describes the manager operational KPI slice as framework-neutral and explicitly says it does not expose a public HTTP endpoint. Authentication, RBAC, venue resolution and live source adapters remain release-gated.
- Issue [#4](https://github.com/kevsm92/horeca_app/issues/4) is open. Its acceptance criteria require actual clock-in counts to be distinct from scheduled shifts; unavailable data must not be presented as zero; order value must not be called captured revenue; and roster writes must require manager authorization, revisions, audit and conflict handling.
- Commit [05db6f6](https://github.com/kevsm92/horeca_app/commit/05db6f6bb4d228eb064693e6c94a785779acd87e) adds a fictional, browser-only weekly roster component and four Node tests for week navigation, scheduled/off semantics, unknown weeks and snapshot isolation. It does not implement persistence, attendance, authorization or roster writes.

## Release status

**Not release-ready; no deployment authorized.** The evidence available here is insufficient to verify the current complete `develop` tree, backend implementation, dependency lockfiles, full test suite, CI status, secret scan or security gates. The README's explicit no-public-endpoint statement is a blocker to any public backend claim. Do not infer that missing evidence means a feature is absent; inspect the full branch before changing implementation.

## Required gates before any release or deployment

1. Re-fetch the current `develop` head and inspect the complete source tree and recent commits.
2. Run the repository's documented test/build commands in a reproducible environment; record exact commands and results.
3. Verify authenticated Python HTTP routes, server-derived venue context, role authorization, session/CSRF controls, secret hygiene and negative cross-venue tests before exposing any API.
4. Verify roster write revision/conflict behavior and audit provenance; never infer attendance from a scheduled shift.
5. Verify menu API and React integration contract, plus table, reservation, inventory, food-safety and payment-mock boundaries.
6. Confirm all data is synthetic, all integrations/payment flows remain offline mocks, and no supplier/customer/staff communications or transactions occur.
7. Do not deploy unless hosting is demonstrably free, non-metered, requires no card and has no credible surprise-billing route. No such hosting verification is recorded here.

## Deferred work / next dependencies

- Complete an authenticated, venue-scoped Python API foundation and connect the existing domain safely.
- Continue issue #4 with verified Python operational aggregates and manager-authorized roster reads/writes; explicitly distinguish zero, unavailable, stale and forbidden values.
- Preserve the approved kiosk-only attendance boundary; no mobile punches.
- Carry workforce self-service, SOP/HACCP evidence, HVAC and camera-assisted opened-item label inspection forward in the dated roadmap.
- Conduct comprehensive validation in the separately scheduled 2027-01-22 to 2027-03-21 window, without skipping focused security tests on each feature.

## Integrity and limitations

This document is a status record only. It does not certify compliance, security, test completion, production readiness or deployment suitability. No production data, credentials, external services or paid resources are used.


## Hourly verification addendum — 2026-12-15 12:04 Europe/Brussels

A follow-up read-only inspection was performed before selecting this increment.

- Re-fetched `develop/README.md`; its blob SHA is `6f0d366cc723103361d4e4890a560784d560f726`. The no-public-HTTP-endpoint and release-gate statements remain present.
- Inspected commit [05db6f6](https://github.com/kevsm92/horeca_app/commit/05db6f6bb4d228eb064693e6c94a785779acd87e) and its full available diff. It adds a browser-only fictional weekly roster and four Node unit tests. The tests cover week-boundary navigation, seven-day shape, scheduled-vs-off semantics, unknown-week handling, and snapshot isolation. They do not test server behavior or authorization.
- Queried GitHub Actions workflow runs for that commit with the push event: **0 runs returned**.
- Queried combined commit statuses: **0 status entries returned**. This is absence of reported CI evidence, not a passing CI result.
- Rechecked the checkpoint file itself; the prior checkpoint already existed, so no duplicate checkpoint was created.

No test command could be executed because repository source checkout/runtime execution is not provided by the available GitHub read interface. No test pass is claimed. The next safe engineering increment remains recovery and inspection of the Python operational-statistics source, followed by focused manager authorization and venue-isolation tests. No API exposure or deployment is approved.
