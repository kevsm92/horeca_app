# HORECA first-release checkpoint — 2026-12-15

## Scope of this checkpoint

This is a documentation-only checkpoint. It records only repository state that was directly inspectable during this run; it is not a release approval, security attestation, or claim that the application is production-ready.

## Verified repository observations

- The repository documents `main` as the reviewed integration baseline and `develop` as the ongoing implementation branch.
- The repository README explicitly says historical sprint ZIP archives are not part of the initialized repository and must be independently verified before integration.
- The README describes a framework-neutral `horeca_ops` operational KPI slice. It says the slice distinguishes explicit zero from unavailable source data and actual clock-ins from scheduled staff.
- The README also states that the KPI slice does not expose a public HTTP endpoint; authentication, RBAC, venue resolution, and live source adapters remain release-gated.
- The current inspected `frontend/src/main.jsx` imports `ManagerOverview`, `WeeklySchedule`, `PythonMenuCatalog`, and `CatalogPos`. It also retains explicitly fictional, in-memory demo workflows. The source labels demo data as synthetic and describes the operational catalog order draft as not submitting orders.
- The frontend source says its demo floor-plan positions are not saved. This remains a known limitation against the broader saved-layout requirement; this checkpoint does not change it.

## Release gates — not verified as passed

1. **Backend/API:** inspect the actual Python application, persistence layer, route registration, session/authentication middleware, venue resolution, RBAC, CSRF/origin controls, and error handling. The README's explicit no-public-endpoint statement means no public backend deployment is approved.
2. **Workforce and roster:** verify manager-authorized venue-scoped roster reads and writes, revision/conflict handling, audit provenance, and actual clock-in events distinct from scheduled shifts. No mobile punch flow is authorized; attendance remains kiosk-only.
3. **Operational metrics:** verify every metric against a real implemented source and trustworthy timestamp. Missing sources must remain unavailable, not be rendered as zero or fabricated live values. Order value must not be described as captured revenue.
4. **Frontend integration:** verify that catalog and manager components consume the intended authenticated Python contracts, with loading/error/empty/forbidden/stale states and no accidental submission side effects. The inspected entry point alone does not establish those component contracts.
5. **Security/privacy:** verify tenant isolation, least privilege, secret hygiene, CSRF/session protections, audit access, data minimization, and synthetic-only fixtures with focused negative tests.
6. **Build and tests:** run the repository's documented test and build commands from a clean checkout, record exact commands and results, and inspect CI status. No test suite or build result was available to verify in this checkpoint.
7. **Deployment and cost:** remain local/offline. No host was verified to satisfy the required no-card, non-metered, no-surprise-billing conditions, and backend security gates are not evidenced as passed. No accounts, services, payment providers, or external integrations were activated.

## Immediate blockers and dependencies

- The repository file inspection available in this run exposed the README and frontend entry point, but attempted reads of likely backend, test, and project-manifest paths returned 404. The actual Python source tree and its test commands therefore need to be located and inspected before code-level release claims can be made.
- The component implementations imported by the frontend entry point were not independently inspected in this checkpoint.
- No reproducible clean-checkout test/build result or CI result was verified.

## Next bounded work

Resume the workforce-foundations stream with one inspectable Python-domain increment: locate the actual roster/staff implementation and tests, then add or extend a single manager-authorized, venue-scoped roster capability with revision conflict protection and synthetic fixtures. Do not duplicate the already documented KPI distinction or claim a public API exists. Keep all work on `develop`; integrate to `main` only through reviewed pull request after release gates pass.

## Cost, data, and branch safeguards

- Additional spend: €0.
- Data: synthetic only; no production guest or staff records.
- Payments, supplier orders, customer communications, payroll submissions, and external integrations: disabled/mocked.
- Deployment: not performed.
- Stable `main`: unchanged by this checkpoint.
