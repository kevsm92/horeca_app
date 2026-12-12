# First-release checkpoint — 2026-12-09

## Scope of this checkpoint

This is a repository-state checkpoint, not a release approval. It records only what was verifiable from the remote `develop` branch during this run.

## Verified repository state

- `develop` contains a HORECA README with the branch policy and zero-spend/synthetic-data safeguards.
- The README describes a framework-neutral `horeca_ops` operational KPI slice. It says explicit zero is distinct from unavailable source data and that actual clock-in records are counted separately from scheduled staff.
- The README explicitly says this KPI slice does **not** expose a public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain release-gated.
- No historical sprint ZIP archives are present in the repository initialization record. Earlier implementation claims cannot be treated as recovered source without fetching and verifying the actual files.
- Probes for likely backend paths (`backend/app.py`, `backend/main.py`, backend requirements and test paths) returned 404 on `develop`. This is not proof that no implementation exists elsewhere in the tree, but the available GitHub file/search access did not expose a testable backend tree.
- Issue #4 remains open and defines the manager operational-statistics/weekly-roster workstream. Issue #5 remains open and defines dashboard sales widgets; those widgets depend on a verified completed-sales source.

## Release-gate assessment

| Gate | Evidence available | Status |
|---|---|---|
| Python HTTP application and authenticated session | README says no public HTTP endpoint; no backend source fetched | Not verified |
| Server-derived venue isolation and manager RBAC | No route/domain source or negative tests fetched | Not verified |
| CSRF/session security and revocation | No implementation or tests fetched | Not verified |
| Weekly roster write/publish revision conflicts | Issue #4 describes acceptance criteria; no implementation source verified | Not verified |
| Operational KPI source provenance and timestamps | README documents only framework-neutral KPI semantics; no live source adapters verified | Partial / not release-ready |
| Sales/recent-sales/top-seller source | Issue #5 explicitly identifies dependency on trusted completed-sale source | Blocked |
| Automated test suite and reproducible build | No test tree or CI evidence inspected successfully | Not verified |
| Secret and synthetic-data scan | No source archive/tree available for a meaningful scan | Not run |
| Deployment safety and €0 hosting | No hosting option verified to be free, non-metered, no-card and without a credible surprise-bill path | Not approved |

## Decision

**No release and no deployment.** Do not expose a public Python backend or claim the manager dashboard/roster is production-ready. Keep work offline/local until the complete source tree, focused tests, authenticated route protections, CSRF/session controls, tenant isolation, secret hygiene and reproducible build are verified. No paid services, external accounts, payment activation, real transactions, real staff/customer data or production integrations are authorized.

## Next implementation dependencies

1. Recover or publish the complete intended Python source tree on `develop`; establish its actual framework, database and test command from source rather than inference.
2. Verify the roster domain/API: manager-only access, venue derived from authenticated context, scheduled versus clocked-in distinction, server-side revision checks, conflict/overlap handling and audit provenance.
3. Add authenticated, venue-isolated read contracts for the verified operational sources. Missing sources must remain unavailable, not be represented as zero.
4. Establish a trusted completed-sale/line-item source before implementing issue #5 aggregation. Define void, cancellation, refund and reversal semantics before ranking or recency widgets.
5. Run focused tests for every increment, then the deferred validation phase's broader regression/security campaign.

## Verification record

- Branch inspected: `develop`.
- README blob on `develop`: `6f0d366cc723103361d4e4890a560784d560f726`.
- README blob on `main`: `000ce24831954f0d7b7e356a9d0012a24abd64ed`.
- Backend path probes: 404 for the candidate paths listed above.
- Code/test execution: **not possible from the files retrieved in this run**; no passing tests are claimed.
- Secret scan: **not run** because the complete source tree was not available.
- Main branch: not modified by this checkpoint.
