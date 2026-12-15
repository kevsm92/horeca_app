# 2026-12-15 — CI import-root diagnosis at exact develop head

## Scope
One bounded engineering-diagnosis increment: identify the first reproducible class of import failure from the newest push-triggered Python CI run. No package-layout change is made until the full repository's import conventions and test dependencies can be reconciled safely.

## Exact source and run
- Repository: `kevsm92/horeca_app`
- Inspected `develop` head before this record: `5bda7d7a97c06e4756413418181d8fde8e971d08` (2026-12-15 05:56:08 UTC), message: `docs: reconcile first-release CI with current develop head`.
- `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7` (unchanged).
- Workflow run #307, ID `49475024117`, push event for the inspected head: failed.
- Job ID `152304390144`: checkout, Python 3.12 setup and pytest installation succeeded; the repository test command failed.
- Exact command: `python -m pytest --import-mode=importlib -vv --tb=long`.
- Pytest reported 951 collected items and 177 collection errors; this is not 177 failed behavioral assertions.

## Root-cause evidence
The first failures in the retrieved job log are:
- `backend/test_break_correction_requests.py` imports `from break_correction_requests import ...`, which fails with `ModuleNotFoundError`.
- `backend/test_horeca_outbox_retry_policy.py` imports `from horeca_outbox_retry_policy import ...`, which fails with `ModuleNotFoundError`.
- `backend/test_kitchen_allergen_gate.py` follows the same top-level-import pattern.

The tests are loaded from the repository root under pytest's `importlib` mode, while these modules are physically in `backend/`. The workflow does not install the repository as a package or configure a package root. The observed failure is therefore consistent with missing package-qualified imports / package-root configuration. This evidence does not yet prove every one of the 177 failures has the same cause.

## Safe remediation decision
Do not add a broad `sys.path` mutation, exclude test directories, reduce discovery, or fabricate compatibility modules. Before changing imports, inspect representative production modules and all sibling tests to select one consistent package strategy (for example, make `backend` an explicit package and use package-qualified imports), then verify the affected focused test subset. Keep prototype package/test collisions and the separately documented stale roster prototype API mismatch distinct.

## Next dependency
A narrowly scoped package-layout remediation with a focused collection/test command, followed by full collection and full-suite CI. Until then, CI remains red and no test pass is claimed.

## Release and operating restrictions
Remain offline/local. No public backend, deployment, external account, credentials, payment activation, transactions, supplier orders, customer communications, real staff/guest data, paid/metered service, subscription, trial or billing change. Synthetic data only; €0 additional spend. No unrelated repository changes.

## Verification boundary
This record is based on GitHub branch metadata, workflow/job metadata, the exact job log and remote source inspection. No local checkout or Python command was run in this increment. No source code or test behavior was changed.
