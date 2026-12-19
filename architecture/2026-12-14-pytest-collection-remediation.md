# 2026-12-14 — pytest collection remediation

## Scope
One bounded CI engineering change: use pytest's path-aware importlib mode to prevent repeated test basenames in the root, backend, prototypes and tests trees from colliding in the global import namespace; mark the purchasing directory as an explicit package so `purchasing.purchase_drafts` is resolvable despite the root-level `purchasing.py` module.

## Evidence driving the change
The exact-head push job for commit `dc4099507aea289f300c1047ff5031f712cccb30` (run [49343230788](https://github.com/kevsm92/horeca_app/actions/runs/49343230788), job `151843966712`) was retrieved. Pytest stopped during collection with 20 errors. The log shows repeated `import file mismatch` errors for identical test basenames across directories and `ModuleNotFoundError: purchasing.purchase_drafts; 'purchasing' is not a package`. This is collection failure, not 20 failing assertions.

## Change
- CI invokes pytest with `--import-mode=importlib`; tests remain included and are not filtered.
- `purchasing/__init__.py` establishes the intended package boundary for purchasing submodules.
- No application runtime, data, API, workflow permissions or deployment configuration changed.

## Verification
This commit only schedules GitHub Actions validation; no local checkout or test execution is available in this run. A green result is **not** claimed. The next gate is to inspect the exact new develop push run, confirm collection completes, and then assess any remaining import or assertion failures. If collection still fails, preserve the full log and fix the next demonstrated namespace issue without excluding tests.

## Restrictions and release decision
€0 spend; no credentials, external accounts, hosting, public endpoints, production data, real transactions or communications. Deployment remains NO-GO until CI is green and all authentication, authorization, CSRF, tenant isolation, privacy, secret and hosting-cost gates are independently verified. `main` is not changed.
