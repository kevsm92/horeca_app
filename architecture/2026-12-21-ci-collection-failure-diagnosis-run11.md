# 2026-12-21 — Current develop CI collection failure diagnosis

## Scope

One focused engineering-quality increment: identify the exact failure mode on the current `develop` head before adding further workforce functionality. This is a diagnosis record, not a claim that tests pass or a workflow repair.

## Verified source state

- Repository: `kevsm92/horeca_app`
- Inspected `develop` head: `7f5ed1132d58fb1737681d40976f078326060f00`
- Current workflow: `Python tests`, run **50885799345** (run 636)
- Run conclusion: **failure**, job `python-tests`, step `Run repository Python tests`
- Pytest stopped during collection: **135 collection errors in 6.55 seconds**; no suite-level pass/fail result is available.

## Root-cause classes visible in the run log

1. **Import-root mismatch:** tests under `backend/` import sibling modules as top-level names (for example `from break_correction_requests import ...`), but the workflow's collection environment does not put that directory on the import path.
2. **Package/module shadowing:** `purchasing` resolves as a top-level module rather than a package, preventing imports such as `purchasing.purchase_drafts`.
3. **Duplicate test basenames:** pytest imports same-named tests from multiple directories as one module (examples include `test_menu_catalog.py`, `test_menu_http.py`, `test_task_engine.py`, and reservation/recipe tests), producing import-file-mismatch errors.
4. **Actual symbol/API drift:** at least one error is not merely path configuration: `test_workflow_task_trigger.py` imports `initialize`, which is absent from the resolved `workflow_task_trigger`; another test expects `Occupancy` from the resolved reservation module and cannot import it.

These are separate failure classes. A blanket `PYTHONPATH` change may address some sibling imports but cannot by itself resolve duplicate test module names, package shadowing, or missing symbols.

## Safe next remediation sequence

1. Preserve this failed run as baseline evidence; do not mark any tests green.
2. Fix collection deterministically: define package/import roots and pytest import mode or package markers; avoid broad path injection that masks collisions.
3. Rename or package duplicate-basename test modules where necessary, then verify the exact collected node count.
4. Resolve each remaining missing-symbol error against the authoritative implementation and test intent; do not add compatibility stubs without verifying semantics.
5. Run the smallest affected test subsets, then the full workflow on the exact new commit. Only report pass after a successful CI run.

## Workforce feature status relevant to the next increment

The recurring weekly preference domain helper and date-applicability helper exist, with a focused unit test module. The employee self-read contract remains explicitly architecture-only and says it is not an HTTP endpoint. The recurring-withdrawal change is in open PR #12 and is not assumed merged. Do not expose a self-read route until persistence, ownership-filtered storage, authenticated principal/capability enforcement, and atomic audit semantics are verified.

## Restrictions and release impact

No source code or workflow configuration was changed by this diagnosis. No tests were run locally. No deployment, public endpoint, real staff data, notification, payroll operation, external service, or spend was involved. Keep `main` unchanged. The current failed CI run is a release blocker; deployment remains prohibited.
