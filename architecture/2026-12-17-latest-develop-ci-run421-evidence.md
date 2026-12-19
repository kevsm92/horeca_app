# 2026-12-17 — latest develop CI collection evidence (run 421)

## Scope
One bounded workforce-foundation unblocker: capture the exact latest CI failure classes from the current develop head. This is evidence capture only; no application or test behavior is changed.

## Exact revision and run
- Repository: `kevsm92/horeca_app`
- Branch/head: `develop` / `cb1dd5a0f503e86c0914d7ab0cd3636d8be2dcdf`
- GitHub Actions: [Python tests run #421](https://github.com/kevsm92/horeca_app/actions/runs/50082733619)
- Python 3.12.16; pytest 9.2.0; workflow command: `python -m pytest --import-mode=prepend -vv --tb=long`
- Checkout, Python setup and test-runner installation succeeded; repository test step failed.
- Collection terminated with **21 errors in 1.79s**, process exit **2**. This supersedes the earlier 20-error summary for the preceding head.

## Directly observed failure classes
1. **Duplicate test-module imports:** pytest imports a same-basename test from a different root. The current log explicitly shows collisions for root vs `prototypes/`, `backend/` vs `tests/`, and prototype vs `tests/`. Examples: `test_task_engine`, `test_workflow_outbox`, `test_roster_publish`, `test_staff_availability`, and `test_sqlite_capacity_guards`.
2. **Missing or shadowed package namespace:** `tests/test_purchase_drafts.py` imports `purchasing.purchase_drafts`, but Python resolves `purchasing` as a non-package module.
3. **Wrong implementation symbol/import:** `test_reservation_changes.py` reaches `prototypes/reservations/reservation_availability.py`, which does not export `Occupancy`.
4. **Additional package identity collision:** `prototypes/recipes/test_recipe_allergen_review.py` remains among collection failures; the previous exact-path inspection found no package marker for that prototype directory.

## Recovery order (preserve every test)
- First resolve the duplicate test-module identity for one bounded pair using explicit package identity; verify the imported module path, not just collection success.
- Separately inspect the `purchasing.py` vs `purchasing/` consumer graph before choosing a package/module migration.
- Correct the reservation import only after confirming the intended symbol's authoritative module and dependent imports.
- Run targeted tests for each changed slice, then rerun the exact workflow command on the resulting head. No broad `sys.path` mutation, test exclusions, assertion weakening or import-mode change as a shortcut.

## Workforce impact and safeguards
Employee break self-service remains gated on a reproducible test baseline and verified session-to-venue principal binding. Keep the projection read-only, own-employee/own-venue, allowlisted and timezone-aware; preserve unresolved unmatched starts. Kiosk-only punch creation remains separate. No mobile punches, payroll, discipline, real staff records or public endpoint.

## Verification and delivery
- Verified remote Actions outcome: **failed; 21 collection errors; exit 2**.
- No local tests were run in this evidence-only increment; no passing tests are claimed.
- Synthetic data only; €0 additional spend.
- No external services, deployment, communications, credentials or live attendance actions.
- `main` remains unchanged.
