# 2026-12-12 — CI collection evidence refresh (run 11)

## Scope
Refresh the pytest collection diagnosis against the actual current `develop` head. This is a bounded verification artifact; it does not claim to repair collection or validate application tests.

## Inspected remote state
- Repository: `kevsm92/horeca_app`
- `develop` before this documentation commit: `9fa9927c6bc5779247978135f8ea74421960df2a`
- `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7` (not modified)
- Latest workflow: [run 49026033650](https://github.com/kevsm92/horeca_app/actions/runs/49026033650)
- Job: [python-tests 150798630360](https://github.com/kevsm92/horeca_app/actions/runs/49026033650/job/150798630360)
- Triggered for the current develop head; completed 2026-12-12 21:04:12Z with conclusion `failure`.

## Exact current failure evidence
The job successfully checked out source, set up Python and installed pytest. The repository test command then exited 2 during collection with **20 collection errors**; no test-suite pass is established.

Observed categories in the current log:
1. Import-file mismatches from duplicate test module basenames. Examples include `test_manager_operational_metrics_wsgi` (backend vs tests), `test_purchasing` (prototypes vs tests), `test_receiving`, `test_reservation_availability`, `test_roster_publish`, and `test_sqlite_capacity_guards`.
2. Package/module collision: `tests/test_purchase_drafts.py` imports `purchasing.purchase_drafts`, but Python resolves `purchasing` to a non-package module, yielding `ModuleNotFoundError: 'purchasing' is not a package`.

The current log's summary names 20 collection failures, including files under `prototypes/`, `purchasing/`, repository root and `tests/`. This is a collection failure, not evidence that the underlying tests themselves failed assertions.

## Safe next action
Use a disposable checkout of this exact head and reproduce the configured CI command under Python 3.12. Trial `--import-mode=importlib` only as a diagnostic for duplicate basenames; separately inspect the root `purchasing.py`, `purchasing/` package and all imports before choosing a compatibility-preserving namespace correction. Do not exclude tests, narrow discovery or add path hacks. Re-run full collection and the complete suite after any repair.

## Workforce dependency decision
The append-only break-event schema/service remains blocked pending trustworthy test collection. Preserve the existing domain contract: kiosk-authenticated actor and server timestamp, venue/staff/shift binding, transactional single-open-break invariant, idempotency, append-only corrections, and explicit unresolved intervals. No scheduled break may be represented as an actual break. No mobile punch flow, health inference, penalties or payroll output.

## Restrictions
Documentation only. No staff/customer data, live integrations, external communications, deployment or spending. This artifact does not claim a code fix or passing tests.
