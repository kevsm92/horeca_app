# HORECA first-release checkpoint — 2026-12-09

## Scope of this checkpoint

This is a release-readiness inventory, not a release approval. The repository README on `develop` explicitly says the repository was initialized on 10 November 2026, historical sprint ZIPs are not part of the repository baseline, and earlier work must be recovered and independently verified before integration.

## Verified repository facts

- Repository: `kevsm92/horeca_app`; working branch: `develop`; `main` is reserved for reviewed integration.
- The fetched `develop/README.md` documents the €0, synthetic-data, no-real-payments and no-unsafe-deployment constraints.
- The README describes a framework-neutral `horeca_ops` operational KPI slice. It says the slice distinguishes explicit zero from unavailable data and counts actual clock-in records separately from scheduled staff.
- The README also states that this slice does **not** expose a public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain release-gated.
- Open issue #4 tracks the manager dashboard and weekly roster; its acceptance criteria require actual clock-in to remain distinct from scheduled shifts and require unavailable data not to be represented as zero.
- Open issue #5 defines recent-sales and top-10 widgets. It explicitly blocks fabricated sales data and depends on a verified completed-sales source and stable menu identifiers.

## Release gate status

| Gate | Status | Evidence / next action |
|---|---|---|
| Reproducible source baseline | **Not verified** | README says historical sprint archives are absent. Recover source changes through Git history/PRs and inspect the actual tree before release claims. |
| Automated test suite | **Not verified** | No test command or test result was available from the inspected README/issues. Inspect project files and run the documented suite before any release decision. |
| Authenticated Python HTTP API | **Blocked / not verified** | README explicitly says no public HTTP endpoint; authentication, RBAC and venue resolution remain follow-up gates. |
| Tenant isolation and authorization | **Not verified** | Require negative cross-venue tests and role checks against actual route handlers before exposing any backend. |
| Session, CSRF and browser-origin protections | **Not verified** | Verify implementation and tests; do not infer from architecture notes. |
| Secrets and dependency hygiene | **Not verified** | Scan actual tracked files and dependency manifests; no scan was run in this checkpoint. |
| React-to-Python menu integration | **Not verified** | Inspect frontend/API source and run contract plus end-to-end tests; do not substitute hardcoded fixtures for verified endpoint reads. |
| Manager roster and KPI accuracy | **Partially documented only** | README documents KPI semantics, but implementation and tests were not independently inspected. Verify revision conflicts, manager authorization, timezone handling, actual punches and unavailable-source states. |
| Payments and external integrations | **Mock/offline only** | No processor activation, real transactions, supplier orders, outbound guest/staff messages or live integrations. |
| Food safety/SOP evidence and camera inspection | **Not release-verified** | Require revision-specific acknowledgements, separate measured check evidence, corrective-action history and human review. Camera outcomes must never certify conformity; no real camera or footage. |
| Deployment and billing safety | **Not approved** | No host was verified as permanently free, non-metered, no-card and free of credible surprise billing. Keep local/offline; do not publish an API. |

## Explicit release decision

**No production release and no public backend deployment.** The inspected evidence is insufficient to establish reproducible tests, authenticated API security, tenant isolation, CSRF protection, secret hygiene or safe hosting. This is a deliberate hold, not a claim that the application is unusable locally.

A static fictional-data demonstration may be considered separately only after its assets are verified to contain no secrets or real personal data and it is clearly labelled as a demo. No such demo was created in this checkpoint.

## Next dependencies

1. Inspect the complete current `develop` tree and commit history; recover only source changes that can be verified.
2. Establish and document exact local install/test commands, then run focused and full suites.
3. Close the authenticated Python API, server-derived venue scope, RBAC, CSRF/session and secret-hygiene gates with negative tests.
4. Verify the menu endpoint and minimal React integration end-to-end.
5. Continue issue #4 roster/KPI slices and issue #5 widget configuration only against authoritative data sources; never synthesize sales as live.
6. Reassess deployment only after security gates pass and a truly no-cost, non-metered host is independently verified.

## Verification record

- Inspected: `develop/README.md` and open GitHub issues #4 and #5 on 2026-12-09.
- Not inspected: full repository tree, source modules, test files, CI results, dependency lockfiles or deployment-provider terms.
- Tests run in this checkpoint: **none** (documentation-only checkpoint; source execution environment was not available).
- Production data, payment services, external accounts and deployment: **not used**.
