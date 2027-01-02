# 2026-12-09 — Python CI failure diagnosis

## Scope

One bounded first-release checkpoint increment: retrieve and classify the full log for the previously recorded red Actions job. This is diagnostic evidence only. No tests, application code, workflow configuration, or runtime settings were changed.

## Evidence

- Repository: `kevsm92/horeca_app`
- Current `develop` head inspected before this increment: `89145b3a3694e9e93dbb4b05fc69419e056d4d06`
- `main` inspected separately: `46115441ddb73212178a6d24f5e5cf832485b3e7`
- Actions run: [Python tests run 30](https://github.com/kevsm92/horeca_app/actions/runs/48275908679)
- Job: `148205486758`
- The job checked out PR #1 merge commit `02082ceeb0a6680f8d81b58cb857a60e0ebae715` (merge of `cd16a9e292df329245108f6b2dcae0bf65093862` into `46115441ddb73212178a6d24f5e5cf832485b3e7`), not the later documentation-only current `develop` head above.
- Python setup and pytest installation succeeded; `python -m pytest -q` exited 2 after collection.
- Pytest reported **20 collection errors in 1.11 seconds**; no test bodies ran.

## Classified failure modes

1. **Duplicate import basenames / flat import namespace:** repeated test module names in repository root, `backend/`, `prototypes/`, `prototypes/menu/`, `prototypes/reservations/`, `prototypes/recipes/` and `tests/` caused pytest import-file mismatches. Examples include `test_menu_catalog.py`, `test_task_engine.py`, `test_reservation_availability.py` and `test_workflow_outbox.py`.
2. **Incorrect package/module resolution:** `purchasing` resolved as a non-package module, preventing imports of `purchasing.po_draft_lines` and `purchasing.purchase_drafts`.
3. **Stale or incompatible test imports:** `prototypes/test_roster_week.py` requests `RosterAccessError`, absent from the imported `backend/roster_week.py`; `test_reservation_changes.py` requests `Occupancy`, absent from the imported `prototypes/reservations/reservation_availability.py`.

These are distinct symptoms. Changing pytest import mode alone might address some basename collisions, but cannot be assumed to repair package shadowing or missing symbols.

## Safe repair sequence

1. Inventory all test files and import roots; choose a single canonical test location for each test module and remove or rename duplicate copies only after comparing their assertions and coverage.
2. Make Python packages explicit where package imports are intended (including `purchasing`) and remove top-level module/package name collisions.
3. Reconcile stale prototype imports against the actual intended domain API; do not add compatibility symbols blindly or weaken assertions.
4. Add a minimal `pytest.ini` only after import layout is understood; validate with a clean Python 3.12 checkout.
5. Run targeted tests for each repaired collection group, then the complete suite; require a green Actions run on the resulting `develop` SHA.

## Release consequence

Release remains **blocked**. The observed job is a collection failure, not a demonstrated application assertion failure. It provides no passing-test count. No local reproduction was performed in this increment. Do not merge to `main`, deploy, or expose a public backend based on this evidence.

The separate release gates remain: authenticated session lifecycle, CSRF/origin enforcement, complete route authorization and venue isolation, secret hygiene, error containment, and verified end-to-end React/Python integration. The repository README explicitly says the operational KPI slice has no public HTTP endpoint.

## Constraints and branch state

€0 additional spend; synthetic data only. No payment activation, transactions, supplier orders, external communications, production guest/staff data, account or billing changes, deployment, or paid/metered services. This record is diagnostic and does not claim tests passed. `main` remains unchanged.
