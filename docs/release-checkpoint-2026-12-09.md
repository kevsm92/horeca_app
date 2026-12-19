# First-release checkpoint — 2026-12-09

## Scope and evidence

This is an evidence-based checkpoint, not a release approval. The inspected branch was `develop`. The repository README identifies this as a development repository and explicitly states that the operational KPI slice has no public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain release-gated.

Additional source files were fetched directly from `develop`:
- `horeca_ops/operational_stats.py` — blob `f6c91aa0f437fe98e2aa5f5308bcce0dc97be3e5`
- `horeca_ops/__init__.py` — blob `86956d07122bfa8e0abfedd32d258393599df61c`
- `tests/test_operational_stats.py` — blob `d368b9036839dc1e1a54f63732f2258c0e098580`
- `tests/test_roster_store.py` — fetched from `develop`

The operational statistics module:
- distinguishes unavailable metrics (`value=None`) from a valid zero;
- requires timezone-aware generated/source timestamps and rejects future source timestamps;
- marks data stale only when a configured freshness threshold is exceeded;
- validates captured sales as non-negative integer cents (excluding booleans);
- keeps actual clocked-in staff as a separate input from scheduled staff.

The KPI test source covers these invariants, timestamp freshness and invalid values. The roster-store test source exercises SQLite revision conflicts, manager authorization, venue separation, invalid overlapping shifts and week boundaries.

## Exact verification result

**No tests were executed in this run.** The connector provided individual source files but not a complete working checkout or repository tree. Therefore no pytest/unittest/CI pass is claimed. Likely project manifests and alternate module paths returned 404 when queried; that is not proof that the repository has no such files.

The repository README was fetched successfully. The exact current `develop` head SHA could not be independently confirmed through the available branch-search response. The repository branch search confirmed that `develop` and `alpha-development` exist; it did not provide branch head SHAs.

## Status by release gate

| Area | Evidence-based status |
|---|---|
| Operational KPI domain | Present as a framework-neutral Python module |
| KPI unit-test source | Present; execution not verified |
| Offline SQLite roster test source | Present; execution not verified |
| Authenticated Python HTTP API | Not verified; README explicitly says no public HTTP endpoint |
| Server-derived venue context and route-level RBAC | Not verified at an HTTP boundary |
| Session/CSRF/origin defenses | Not verified |
| Trusted live sources for sales, orders, kitchen, tables or reservations | Not verified; keep unsupported metrics unavailable |
| React-to-Python end-to-end integration | Not verified in this checkpoint |
| Reproducible dependency/CI and secret scans | Not verified |
| Free, non-metered, card-free hosting without credible surprise billing | Not verified |

## Release decision

**Not release-ready; remain offline/local.** Do not expose a public backend or publish a live demo from this evidence. Authentication, CSRF/session controls, server-derived tenant isolation, route authorization, secret hygiene, reproducible dependencies and relevant automated tests have not been independently verified. No hosting provider meeting the required zero-cost conditions has been established.

No accounts, credentials, services, payment providers, transactions, external communications, supplier orders or charges were created. No production guest/staff data was used. No unrelated repository was accessed.

## Next dependencies

1. Obtain a complete current `develop` checkout/tree and confirm its exact head SHA.
2. Execute the focused KPI and roster tests in a reproducible environment; record exact commands and results.
3. Inspect CI, dependency manifests, migrations and secret/synthetic-data checks.
4. Verify the authenticated, venue-scoped Python HTTP boundary before connecting React to operational endpoints.
5. Continue issue #4's roster/dashboard slices only against verified Python domain code; preserve scheduled-versus-actual attendance and manager authorization.
6. Keep issue #5 sales widgets blocked until a trusted completed-sale source and aggregation semantics are verified; never fabricate sales or revenue.
7. Reassess all security gates before deployment. Keep `main` unchanged pending reviewed integration.

## Constraints retained

€0 additional spend; synthetic data only; no live payment providers, transactions, supplier orders, guest/staff communications, production data, external integrations, public backend, or unrelated repository changes.
