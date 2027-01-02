# First-release checkpoint — 2026-12-09

## Scope and evidence

This checkpoint records only what was independently verifiable in the GitHub repository on 2026-12-09. It is not a release approval.

- Repository: `kevsm92/horeca_app`
- Working branch: `develop`
- Stable branch: `main` (left unchanged)
- Verified develop README: describes a framework-neutral `horeca_ops` operational KPI slice; explicitly says it does not expose a public HTTP endpoint and that authentication, RBAC, venue resolution and live source adapters remain release-gated.
- Verified main README: repository initialization and €0/synthetic-data safeguards; no claim of production readiness.
- Verified open issue #4: dashboard/weekly roster acceptance criteria; actual clock-ins must be distinct from scheduled shifts, unavailable data must not be shown as zero, and manager roster writes require server-side revision/conflict checks.
- Verified open issue #5: configurable “Recently sold” and “Top 10 best sellers” widgets. These depend on an authoritative completed-sales source; configuration/read foundations may precede it, but fabricated sales are prohibited.

## Verification limitations

The GitHub connector could read the two README files and issue metadata, but attempts to retrieve likely implementation/test paths returned 404, and repository code search returned no indexed matches. The reachable commit listing exposed only commit `46115441ddb73212178a6d24f5e5cf832485b3e7`; it did not provide a verifiable implementation/test inventory. Therefore this checkpoint does **not** assert that the domain prototypes, tests, roster implementation, menu API, or React integration are present or passing. Historical sprint archives are not in the repository according to the README.

## Release gate assessment

**Not release-ready; remain local/offline.** No public backend or deployment is authorized by this evidence.

Blocking gates:
1. Recover and inspect the actual source tree and tests on `develop`; identify the real Python application, SQLite persistence, React client and build/test commands.
2. Verify authenticated session handling, server-derived venue scope, route-level authorization/RBAC, CSRF/origin protections, session revocation and secret hygiene before any HTTP exposure.
3. Verify focused cross-tenant negative tests and concurrency/revision checks for roster writes; ensure scheduled shifts never imply attendance.
4. Verify menu/catalog Python-to-React integration and contract tests without replacing the dormant table client.
5. Establish authoritative completed-sale semantics before implementing sales widgets: exclude cancelled/voided lines, define refund/reversal handling, use stable menu IDs and trustworthy timestamps. Until then, sales widgets must report unavailable rather than synthetic live figures.
6. Run reproducible Python tests, frontend build/tests, secret scan and synthetic-data scan from the recovered source. Record exact commands and outcomes.
7. Only consider hosting after independently verifying a genuinely free, non-metered plan with no card requirement or credible surprise-billing path, and after every backend security gate passes.

## Prioritized pending backlog

- **P0 — source recovery:** obtain the actual latest `develop` tree and CI/test configuration; reconcile any local/archived work against remote history without overwriting remote work.
- **P0 — API security:** authenticated Python HTTP boundary, venue resolution, authorization, CSRF/origin and session lifecycle tests.
- **P1 — issue #4:** finish manager-authorized weekly roster reads/writes with revision conflicts, audit provenance and synthetic staff; retain kiosk-only attendance (no mobile punches).
- **P1 — issue #5 first slice:** persistent venue-scoped widget preferences; manager/owner-only mutation; omit disabled widgets from response; do not fabricate sales data.
- **P1 — issue #5 data dependency:** define and verify completed-sale, void, refund and reversal source before aggregation/cache implementation.
- **P2 — workforce foundations:** onboarding/offboarding, employee self-service, availability/swaps, timezone-aware kiosk punches and breaks, correction/appeal workflow; no intrusive monitoring or automated sanctions.
- **P2 — mandatory SOP/HACCP/HVAC and opened-perishable label inspection:** versioned SOP acknowledgements distinct from physical check evidence, deviation/corrective-action/recheck chain, synthetic camera fixtures, human-readable OPENED ON timestamp reconciliation, and privacy-preserving evidence export.
- **P2 — deferred roadmap:** table detail/hardening, mocked payments/reconciliation, adapters, QR safeguards, integration QA, analytics/privacy and deployment review remain pending unless independently verified in source.

## Cost, privacy and operational constraints

No external service, account, credential, payment provider, supplier order, customer/staff communication, production data, paid/metered service or deployment was used. All future fixtures remain fictional. Payment, email, calendar, POS, accounting and payroll integrations remain offline mocks. No changes were made to unrelated repositories.

## Next dependency

Recover a readable source tree for the current `develop` head and run its documented tests before making implementation claims or attempting a release candidate.
