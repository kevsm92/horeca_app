# 2026-12-29 — Python CI collection triage (run 1161)

## Scope

This increment records the newly verified failure at the current `develop` head and isolates the next safe remediation unit. It changes no application code, test behavior, or CI configuration.

## Verified source and branch state

- Repository: `kevsm92/horeca_app`.
- `develop` head inspected before this write: `7385942411e9e105d06f301e10e36a835b9041cc` (2026-12-29 16:59:35 UTC).
- `main` head: `46115441ddb73212178a6d24f5e5cf832485b3e7`; unchanged.
- Workflow: `.github/workflows/python-tests.yml`, blob `9e4b250ce19bdb42d75f04ec370fb2d2ba1353ec`.
- Current workflow runs pytest 3.12 with `PYTHONPATH=backend` and `--import-mode=importlib`.

## Exact CI evidence

- GitHub Actions run: [Python tests #1161](https://github.com/kevsm92/horeca_app/actions/runs/52569638653).
- Run ID: `52569638653`; job ID: `162658069757`.
- Job conclusion: **failure**. Checkout, Python setup and pytest installation succeeded; the repository test step failed.
- Pytest stopped during collection with **67 errors in 4.25s**, exit code 2. No test suite execution/pass is established.

Representative errors from the job log:

1. `backend/test_roster_publish.py`: import cannot find `create_app` from `roster_publish`.
2. `prototypes/test_task_engine.py`: import cannot find `connect` from `task_engine`.
3. `python/test_manager_kpi_snapshot.py`: import cannot find `Reading` from `manager_kpi_snapshot` (resolved to `backend/manager_kpi_snapshot.py`).
4. `python/test_manager_snapshot.py`: `ModuleNotFoundError: manager_snapshot`.
5. `reference/test_inventory_ledger_sqlite.py`: `ModuleNotFoundError: inventory_ledger_sqlite`.
6. `workforce_rules/test_workforce_rules.py`: expected exports cannot be imported from the resolved `workforce_rules` module.

The errors span backend, prototypes, python, reference and workforce_rules. They are not evidence of 67 independent behavioral regressions. The mixed failure signatures indicate test-module import-root/name collisions and missing sibling-directory import roots under the current single `PYTHONPATH=backend` plus importlib configuration. The exact log does not justify a blanket path change or a claim that one root cause explains every error.

## Safe remediation boundary

1. Preserve the current workflow and source until a reproducible local/CI collection matrix is available.
2. Inventory duplicate top-level module basenames and each test directory's intended sibling imports.
3. Choose explicit package-qualified imports or per-directory test configuration; avoid adding every directory to a global `PYTHONPATH`, which can silently bind tests to the wrong same-named module.
4. Add a collection-only CI stage that reports all import errors without running mutating/integration tests; then run focused test directories with explicit import roots.
5. Verify the complete suite only after collection is deterministic. Do not mask failures with broad ignores, `--continue-on-collection-errors`, or permissive fallback imports.

## Delivery status

- This is a CI diagnosis/documentation increment only.
- No application code or CI workflow was modified.
- No tests were run locally in this environment. The only verified test result is the failing GitHub Actions run above.
- No deployment, external integration, real data, paid service or billing action was used.
- Next dependency: create a small, isolated import-resolution remediation after mapping the colliding modules and validating it against focused collection tests.
