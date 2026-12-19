# 2026-12-14 — Deployment gate: current-head CI failure detail

## Scope
One read-only deployment-readiness increment: inspect the latest `develop` ref, its open integration PR, and the actual failing GitHub Actions job log. No code, workflow, hosting, or account changes.

## Verified state
- Repository: `kevsm92/horeca_app`
- `develop`: `c835225c9e9915e0e60e32f83fa4b3460063b831` — `docs: record latest red CI run as deployment blocker`, committed 2026-12-14 01:57:46 UTC.
- `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7` (initialization commit); no write to main occurred.
- PR #1: open, unmerged, head `c835225c9e9915e0e60e32f83fa4b3460063b831`, base `main`, mergeability state `unstable`.
- Current-head Actions run: [49195168845](https://github.com/kevsm92/horeca_app/actions/runs/49195168845), Python tests, completed with failure.
- Job: `python-tests`, ID `151339291508`; checkout, Python setup and pytest installation succeeded; repository test step failed.

## Newly established failure detail
The current-head job log confirms **20 collection errors in 1.65 seconds**, followed by pytest exit code 2. This is not a failing assertion suite; pytest did not reach normal test execution.

Observed classes of collection failure:
1. **Duplicate test module basenames/import collisions**: root, `backend/`, `prototypes/` and `tests/` contain files with the same `test_*.py` module names. Pytest imports one module then rejects another because its `__file__` differs. Examples include `test_menu_catalog`, `test_menu_http`, `test_reservation_availability`, `test_task_engine`, `test_workflow_dead_letter`, `test_workflow_outbox`, `test_roster_publish` and `test_sqlite_capacity_guards`.
2. **Package resolution collision**: imports such as `purchasing.po_draft_lines` and `purchasing.purchase_drafts` fail because Python resolves `purchasing` as a non-package module.
3. **Prototype API mismatch**: `reservation_changes.py` imports `Occupancy` from `reservation_availability`, but that symbol is absent in the imported prototype module.
4. **Additional package/test collisions**: `tests/test_manager_operational_metrics_wsgi.py` and other nested tests collide with same-basename modules already imported from `backend/`.

The log ends with 20 named collection errors and `Interrupted: 20 errors during collection`. Do not describe this as 20 failing assertions or infer the number of tests that would pass after collection.

## Deployment decision
**NO-GO remains in force.** Do not expose a backend, publish a static demo, or choose a host. Existing gates remain unproven: complete session lifecycle, CSRF/origin enforcement, deny-by-default route authorization, tenant-isolation negative tests, secret hygiene, operational retention/access controls, and a verified no-card/non-metered/no-overage/no-auto-upgrade host.

## Focused remediation sequence
1. Establish an explicit pytest collection/package strategy: make package boundaries unambiguous and/or use importlib collection mode where appropriate; do not exclude duplicate tests merely to obtain a green run.
2. Resolve `purchasing` module/package shadowing with explicit package structure and import paths.
3. Reconcile the reservation prototype contract (`Occupancy`) with its consumers using a focused compatibility test.
4. Re-run collection first, then the narrow affected test groups, then the complete suite; preserve exact counts and logs.
5. Reassess deployment only after successful reproducible CI and independent evidence for every security, privacy and cost gate.

## Safety and verification limits
This increment inspected GitHub refs, PR metadata, Actions run/job metadata and the decoded job log. It did not execute local tests, alter application code, rerun CI, select a hosting provider, create an account, change billing, or deploy. No test is claimed as passing. Synthetic-data-only and €0 constraints remain unchanged.

**Outcome: deployment blocked; main untouched.**
