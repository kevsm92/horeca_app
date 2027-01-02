# Python CI collection failure triage — 2026-12-31

## Scope and evidence

This is a diagnostic record for the current `develop` head at the time of inspection:

- Head: `15283ccf66409f9dbd6f4bf4ccb14e1b48d5aa28`
- Workflow: `.github/workflows/python-tests.yml`
- Run: [Python tests #1317](https://github.com/kevsm92/horeca_app/actions/runs/53012718382)
- Job: [python-tests](https://github.com/kevsm92/horeca_app/actions/runs/53012718382/job/164146288024)
- Result: failed during pytest collection; 2,271 items were discovered and 67 collection errors were reported. The suite did not reach normal test execution.

The workflow currently invokes:

```yaml
env:
  PYTHONPATH: backend
run: python -m pytest --import-mode=importlib -vv --tb=long
```

The comment in the workflow says importlib mode avoids collection-time sibling-module import failures, but the latest run shows that a single `backend` path does not satisfy imports in other test directories.

## Observed failure classes

The downloaded job log confirms several distinct classes, including:

1. **Sibling module not importable from a nested test directory** — for example, `prototypes/test_stock_event.py` cannot import `stock_event`, and `python/test_manager_snapshot.py` cannot import `manager_snapshot`.
2. **Wrong same-named module resolved** — `prototypes/test_task_engine.py` imports the repository-root `task_engine` module, which does not expose the legacy `connect` symbol expected by that prototype test.
3. **Package/module identity mismatch** — `workforce_rules/test_workforce_rules.py` cannot resolve the expected `EvaluationStatus` export from the imported `workforce_rules` namespace.
4. **Cross-directory package import failures** — examples include backend workflow tests and prototype menu, inventory, receiving, recipe, reservation, table, SOP and roster tests.

These are collection/import failures, not evidence that the underlying feature assertions failed. The complete error summary lists 67 failing test modules.

## Safe remediation plan

Do not hide this failure by excluding test folders, using `--continue-on-collection-errors`, or reducing the CI command to a narrow subset and calling it green.

1. Inventory all test modules with top-level sibling imports and identify duplicate top-level module names before changing import resolution.
2. Give each prototype area an explicit Python package boundary (including stable `__init__.py` files where appropriate) and migrate its tests to package-qualified imports. Avoid relying on whichever directory happens to be first on `sys.path`.
3. Resolve the `task_engine` name collision explicitly: the prototype tests must import the intended prototype implementation, not the repository-root module. Do not add a global path ordering that silently changes which implementation other tests import.
4. Resolve the `workforce_rules` package export/import contract at its owning package rather than injecting a competing module path.
5. Keep the existing broad pytest collection command as the release gate. Validate each package migration with focused tests, then run the full workflow and inspect the new job log.

## Current safety and delivery status

- No production data, credentials, external services, or paid tools were used.
- No workflow exclusions or weakened test gates were introduced.
- No runtime behaviour or employee records were changed.
- This diagnostic does not establish a passing test result. The latest full Python CI run remains failed at collection.
- `main` must remain untouched until the full suite is repaired and verified.

## Next bounded increment

Repair one import namespace at a time, beginning with a clearly isolated prototype package, and add a focused collection check that proves both the intended module path and expected exported symbols. Only then proceed to the next namespace.
