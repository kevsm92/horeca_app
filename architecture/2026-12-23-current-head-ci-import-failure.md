# 2026-12-23 — Current develop CI collection failure diagnosis

## Scope
One bounded validation milestone: inspect the latest GitHub Actions run on the exact current `develop` head and identify the first actionable test-collection failure. No application behavior is changed.

## Verified source and CI state
- Inspected branch `develop`: `b4dd7e4d090a25432409ba219cefbb73ee699b88`.
- Inspected branch `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7`; unchanged.
- Inspected open issue #4 (manager dashboard and weekly roster); the workforce feature workstream remains active.
- GitHub Actions run 758, job 158691366622, ran against the exact develop SHA above on 2026-12-23 15:05:27Z and completed with failure at 15:05:48Z.
- The workflow ran `python -m pytest --import-mode=prepend -vv --tb=long` on Python 3.12.16 / pytest 9.2.0.
- Collection reached 1,389 items but reported 138 collection errors; the run stopped before executing tests.

## First actionable failure
`backend/test_break_correction_requests.py` imports `from break_correction_requests import ...`, which fails with `ModuleNotFoundError: No module named 'break_correction_requests'` under the repository-root pytest import configuration. The next reported failure is the same class of issue for `employee_shift_swap_offer`. The output lists many further backend tests failing during module import; these are not evidence of 138 independent product defects.

## Diagnosis and safe next step
The suite mixes package-qualified imports (for example `from backend...`) with legacy bare sibling-module imports. With pytest importing test modules as `backend.test_...` from the repository root, the sibling modules are not necessarily on `sys.path`. Prior notes on package identity and collection remediation exist, but the latest run proves the current head still fails at collection; prior proposed fixes must not be treated as verified.

Next engineering increment should inventory all distinct bare-import roots from the collection log and choose one consistent package/import strategy. Prefer converting tests to package-qualified imports or an explicit, minimal test configuration over adding broad runtime path mutation. Validate with the complete collection command and focused tests before any feature implementation is committed as tested. Avoid mass mechanical rewrites until import collisions and same-named modules are inventoried.

## Verification status and constraints
- Verified: exact head, workflow command, Python/pytest versions, 1,389 collected / 138 collection errors, first two missing-module import failures.
- Not verified: any test execution beyond collection; no pytest tests passed in this run.
- No source/test code changed; no local Python runtime is available through the GitHub connector, and the exact-head CI gate is red. Do not commit unverified application changes while this gate remains unresolved.
- Synthetic data only. No public API exposure, external communication, payment activity, deployment, paid services or additional spending.
- `develop` receives this diagnostic note only. `main` remains untouched.
