# 2026-12-12 — Develop CI collection evidence (run 48916116077)

## Scope
One bounded diagnostic milestone: inspect the complete failing Python test job log on the current workforce-foundations baseline. This is evidence capture only; it does not claim a code fix or passing tests.

## Verified source and CI state
- Repository: `kevsm92/horeca_app`
- Target branch: `develop`
- Inspected develop head (also recorded in the contemporaneous CI gate): `6fc4bfe5a50cbe346c56cf2f7cc147e752d86220`
- Workflow run: [48916116077](https://github.com/kevsm92/horeca_app/actions/runs/48916116077)
- Failed job: [python-tests / 150443413541](https://github.com/kevsm92/horeca_app/actions/runs/48916116077/job/150443413541)
- Runner: GitHub-hosted Python 3.12.16
- Command: `python -m pytest -vv --tb=long`
- Result: **20 collection errors; pytest exited 2.** Checkout, Python setup and pytest installation succeeded.

## Additional failure details confirmed from the full log
1. Duplicate test-module basenames cause import-file mismatches across root, `backend/`, `prototypes/`, `prototypes/reservations/`, `prototypes/recipes/`, `purchasing/` and `tests/`. Examples include `test_task_engine`, `test_workflow_dead_letter`, `test_workflow_outbox`, `test_manager_operational_metrics_wsgi`, `test_reservation_availability` and `test_roster_publish`.
2. `tests/test_purchase_drafts.py` cannot import `purchasing.purchase_drafts`: Python resolves `purchasing` as a non-package module.
3. `test_reservation_changes.py` imports `Occupancy` from `prototypes/reservations/reservation_availability.py`, but that symbol is not exported there.
4. The log lists 20 affected modules. This is a collection failure, so no test assertions are reported as executed successfully.

## Safe next actions
- Reproduce the exact CI command in a clean Python 3.12 checkout.
- Trial `--import-mode=importlib --collect-only` without committing or changing test discovery. Record all residual failures; this option is only a candidate for duplicate-basename collisions.
- Independently resolve the `purchasing.py` versus `purchasing/` package identity and the missing `Occupancy` public symbol by inspecting callers and intended domain contracts.
- Keep every test discoverable. Do not use `testpaths` to hide directories, ignore patterns, skips, path hacks, or weakened assertions as a workaround.
- After focused collection and behavior checks pass, run the full workflow on the exact candidate SHA before resuming the append-only kiosk break-event implementation.

## Workforce dependency and safeguards
The break-event contract remains design-only. Scheduled breaks are not evidence of actual breaks; open intervals remain unresolved and are not auto-closed. No mobile punch flow, live kiosk integration, payroll output, employee health data or disciplinary automation is introduced by this diagnostic.

## Verification boundary
The remote job log was inspected; no local Python execution was available in this run. No application or test behavior was changed and no tests are claimed as passing. No deployment, external integration or spending occurred. `main` remains untouched.
