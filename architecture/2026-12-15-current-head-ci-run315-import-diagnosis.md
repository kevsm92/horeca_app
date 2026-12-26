# 2026-12-15 — First-release checkpoint: exact-head CI failure diagnosis (run 315)

## Scope
One bounded checkpoint increment: classify the current `develop` Python CI failure from the exact head's job log. This is diagnosis and release-gate evidence only; no source or workflow behavior is changed.

## Exact refs and execution
- Repository: `kevsm92/horeca_app`
- Target branch: `develop`
- Inspected head: `db1099e10aee758d6789a4f2ba8e4a3ad64d10fd`
- Stable branch `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7` (unchanged).
- Workflow: [Python tests run 315](https://github.com/kevsm92/horeca_app/actions/runs/49525485490), push event, completed 2026-12-15 11:05:37 UTC; conclusion **failure**.
- Job: [python-tests](https://github.com/kevsm92/horeca_app/actions/runs/49525485490/job/152475810197).
- Setup, checkout, Python 3.12 setup and pytest installation succeeded. The repository test command failed during collection.
- Configured command: `python -m pytest --import-mode=importlib -vv --tb=long`.
- Pytest summary: **177 collection errors**; exit code 2. These are import/collection errors, not 177 failed behavioral assertions.

## Concrete root-cause evidence
The first reported errors are top-level imports from modules physically located under `backend/`, but the repository root is the test invocation's import root:
- `backend/test_break_correction_requests.py`: `from break_correction_requests import ...` → `ModuleNotFoundError`.
- `backend/test_horeca_outbox_retry_policy.py`: `from horeca_outbox_retry_policy import ...` → `ModuleNotFoundError`.
- `backend/test_kitchen_allergen_gate.py`: `from kitchen_allergen_gate import ...` → `ModuleNotFoundError`.
- `backend/test_kitchen_expedite.py`: `from kitchen_expedite import ...` → `ModuleNotFoundError`.

The workflow file `.github/workflows/python-tests.yml` currently invokes pytest with `--import-mode=importlib`, but neither installs a backend package nor sets a package-root/import configuration. The evidence supports an unresolved package/import-root mismatch. It does **not** establish that every one of the 177 errors shares the same cause; later errors may include independent package collisions or missing dependencies.

## Safe decision and next dependency
Do not hide errors by narrowing test discovery, broadly mutating `sys.path`, adding speculative shims, or treating collection as a pass. Next, inspect representative production modules and all sibling import conventions, then choose one coherent package strategy (package-qualified imports or a deliberately configured package root). Validate a small affected subset first, followed by full collection and the complete suite. Keep any unrelated prototype/test namespace collisions distinct.

## Release gate and restrictions
**NO-GO; remain offline/local.** CI is red at the exact current head. No authenticated public Python API, complete authorization/tenant isolation, session/CSRF/origin protection, secret hygiene, or end-to-end React/Python verification is certified. No deployment or public endpoint is approved. No hosting provider is verified as truly free, non-metered, card-free and free of credible surprise billing.

Synthetic data only; €0 additional spend. No external accounts/credentials, live integrations, payment activation, transactions, supplier orders, customer communications, real staff/guest data, subscriptions, trials, billing changes or paid/metered services. No local checkout or test command was available in this run; no local test pass or source-code fix is claimed.
