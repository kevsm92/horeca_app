# 2026-12-09 — First-release checkpoint (evidence-based)

## Decision

**Not release-ready. Keep the system private/offline and synthetic-data-only.** This checkpoint records the verified repository state; it is not a production approval, security certification, or claim that all roadmap features are integrated.

## Source and branch state inspected

- Repository: `kevsm92/horeca_app`
- Working destination: `develop`
- Reviewed baseline: `main`
- The GitHub compare operation reports `develop` ahead of `main` by 1,586 commits and `main` behind by 0 at inspection. The comparison is too large to treat as a complete code review.
- `README.md` explicitly describes the repository as development work and says the manager KPI slice has no public HTTP endpoint.
- No changes were made to `main`.

## Verified implementation inventory

The inspected `develop` tree contains substantial, separately testable Python domain slices, including:

- Manager operational metrics and a private WSGI adapter factory.
- Weekly roster, revision/publication, coverage and presence projections.
- Kitchen ticket/routing/reconciliation modules.
- Table seating constraints and SQLite race/concurrency tests.
- Payment/offline adapter and refund/reconciliation prototypes.
- SOP revision, acknowledgement, inspection, corrective-action, recheck and verification modules.
- A Python pytest GitHub Actions workflow targeting `develop` and `main`.

The inspected WSGI adapter is a factory only; it does not start a server. It expects trusted host-injected session and metric-loader functions, derives venue scope from the trusted principal, requires manager/owner role plus an explicit permission, serves GET only, rejects unexpected query parameters, checks returned venue identity, and maps unexpected ordinary loader exceptions to a generic 503 response. This is a useful private adapter boundary, not proof of a complete authentication/session/CSRF deployment.

## Release gate status

| Area | Checkpoint status | Remaining evidence/dependency |
|---|---|---|
| Domain modularity | Multiple focused Python modules and tests exist | Reproducible full checkout/test run against current develop head |
| Manager dashboard data | Read-only KPI adapter and privacy controls exist | Authenticated host integration, trusted source adapters, end-to-end negative tests |
| Weekly roster | Draft/revision/publication and supporting modules exist | Verify complete route integration, conflict handling and manager RBAC end-to-end |
| Sessions | Browser-session migration/design exists | Implement and verify login/logout, rotation, expiry, revocation and secure cookie lifecycle |
| CSRF/origin | Not verified end-to-end | Cookie-session CSRF and browser-origin negative tests for every state-changing route |
| Tenant isolation | Adapter derives venue from principal and checks result venue | Prove isolation across all persistence/API paths, including forged tenant inputs |
| Food safety/SOP | SOP domain slices exist | Verify one complete synthetic deviation → corrective action → recheck → manager verification path and evidence export permissions |
| Menu API / React integration | Not established by this checkpoint | Verify authenticated Python menu endpoint and React consumption before treating menu flow as integrated |
| Payments/integrations | Offline/mock prototypes only | Keep processors, submissions and external communications disabled |
| Deployment/cost | No host independently verified as no-card, non-metered and no-surprise-billing | No deployment; re-evaluate only with current official terms and account-level proof |

## Test and CI evidence

- The inspected workflow definition runs `python -m pytest -q` on push and pull requests for `develop` and `main`.
- This checkpoint did **not** execute a local checkout or pytest run.
- A workflow definition is not evidence of a successful workflow run. No passing CI result is asserted here.
- No secret-scan result is asserted.
- The inspected prior deployment-readiness note records no Actions evidence for the head it assessed; current successful CI evidence remains a release dependency.

## Cost, privacy and operational restrictions

No accounts, credentials, hosting, payment providers, trials, subscriptions, billing settings, paid services, supplier orders, customer communications, real transactions or production guest/staff data were created or activated. No deployment was attempted. All development remains subject to the €0 limit and synthetic-data-only boundary.

## Next dependencies

1. Obtain a reproducible checkout of the exact current `develop` head and run focused tests plus the full pytest suite; record exact command, counts and exit status.
2. Run secret/synthetic-data checks and inspect successful Actions evidence.
3. Close and verify session lifecycle, CSRF/origin, deny-by-default authorization and tenant-isolation paths before any public backend exposure.
4. Verify the menu Python API → React read path with contract and end-to-end tests.
5. Verify the synthetic food-safety corrective-action vertical slice and authorized evidence export.
6. Reassess static-demo hosting only if current official terms prove no card, no metering, no paid overage/automatic upgrade and safe quota exhaustion. Otherwise remain offline.

## Checkpoint conclusion

The repository has meaningful modular development artifacts, but the inspected evidence is insufficient for a first public release. The correct outcome is continued private development on `develop`; `main` remains untouched.
