# 2026-12-12 — Python CI collection failure: verified diagnosis

## Scope
One bounded integration-QA milestone: retrieve and classify the complete GitHub Actions log for the previously recorded failing Python workflow. This is a diagnosis artifact only; no application code or test behavior is changed in this increment.

## Exact evidence
- Repository: `kevsm92/horeca_app`
- Workflow run: [48405027689](https://github.com/kevsm92/horeca_app/actions/runs/48405027689)
- Job: `python-tests`, job ID `148664800697`
- Event: pull request #1; checked-out merge commit: `831606b0644f88d326de862f528ba77970e38f14`
- PR head shown by the checkout log: `769e2f7d170af74bf1d509581e15a1eef4ab6a7e`
- Test command actually executed: `python -m pytest -q`
- Outcome: exit code 2; **20 collection errors in 1.88 seconds**. No test cases completed, so this run provides no passing-test evidence.

## Failure classification

### A. Duplicate module basenames / import-path collisions
Pytest imports test modules as top-level names because the repository has duplicate basenames across directories and the directories are not consistently package-qualified. The log shows collisions including:
- `test_recipe_allergen_review`: `prototypes/menu/` vs `prototypes/recipes/`
- `test_menu_catalog`: root, `prototypes/`, and `prototypes/menu/`
- `test_menu_http`: root vs `prototypes/menu/`
- `test_reservation_availability`: root vs `prototypes/reservations/`
- `test_sop_acknowledgements`: `backend/` vs `prototypes/`
- `test_manager_operational_metrics_wsgi`: `backend/` vs `tests/`
- `test_roster_publish`, `test_sqlite_capacity_guards`, `test_workflow_dead_letter`, `test_workflow_outbox`, and `test_workflow_task_trigger`: backend/root-or-tests duplicates.

The failure is not caused by stale bytecode in a fresh GitHub-hosted checkout: the log shows a clean checkout into a new runner workspace. The pytest hint about deleting `__pycache__` is generic; do not treat cache deletion as the repair.

### B. Package/module shadowing and incompatible imports
- `purchasing/test_po_draft_lines.py` and `tests/test_purchase_drafts.py` cannot import `purchasing.*`; Python resolves `purchasing` to a non-package module instead of the intended package.
- `prototypes/test_roster_week.py` imports `RosterAccessError`, which is not exported by the resolved `backend/roster_week.py`.
- `test_reservation_changes.py` imports `Occupancy`, which is absent from the resolved `prototypes/reservations/reservation_availability.py`.

These are separate import/package/API compatibility defects. A collection-only fix for duplicate basenames will not necessarily resolve them.

## Safe repair sequence (not implemented in this milestone)
1. Establish a single explicit pytest collection policy. Prefer package-qualified imports with intentional `__init__.py` boundaries or use `--import-mode=importlib` after verifying all existing absolute imports. Do not blindly rename or move large groups of tests.
2. Resolve `purchasing` shadowing by inspecting the exact module/package layout and choosing one canonical import path; add a focused import smoke test.
3. Reconcile roster and reservation test imports against the canonical public API. If an API was intentionally removed, update the stale test only with evidence of the intended replacement; otherwise restore a compatible export.
4. Run each affected collection target independently, then the complete repository suite. Preserve all security, tenant-isolation, concurrency and domain assertions.
5. Require a green workflow on the exact resulting `develop` commit before any PR #1 integration decision.

## Verification boundary
This milestone inspected the full remote Actions log and recorded its concrete failures. It did not execute local tests, modify application code, or claim a passing test. No test count is reported as passed. No deployment, external integration, real data, real transactions, paid service or account change occurred. Spending remains €0. `main` remains untouched.
