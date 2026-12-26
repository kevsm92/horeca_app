# 2026-12-18 05:00 — workforce CI current-head gate

## Scope
One bounded milestone: reconcile the latest `develop` commit with its exact-head CI result and preserve the release blocker. This is a verification/documentation increment only; no runtime behavior or tests are changed.

## Verified GitHub state
- Repository: `kevsm92/horeca_app`
- Branch: `develop`
- Inspected head: `15c6ca0f3ab8d46156bc93f240aff80109b2fc97`
- Head message: `docs(workforce): record exact CI collection failure diagnosis`
- Parent: `4420e977a2c8acaad6955db7438ff2e08be558b0`
- Exact-head Actions runs:
  - [Push run 446](https://github.com/kevsm92/horeca_app/actions/runs/50213331680) — completed, conclusion **failure**.
  - [PR run 447](https://github.com/kevsm92/horeca_app/actions/runs/50213337568) — completed, conclusion **failure**; PR #1 targets `main`.
- Both runs check out the exact inspected SHA. The latest prior log diagnosis for this same workflow/command recorded 1,273 collected items and 133 collection errors (pytest exit 2), comprising unresolved backend sibling imports, duplicate test-module basenames, top-level module shadowing, and a stale reservation symbol import. This run's metadata confirms the failure persists but does not itself expose fresh stdout/stderr; do not assume the error count is unchanged without retrieving its job log.
- `main` head independently verified: `46115441ddb73212178a6d24f5e5cf832485b3e7`.

## Workforce feature status
The evidence-aware onboarding readiness function and its six unit tests exist in `backend/staff_onboarding_readiness.py` and `backend/test_staff_onboarding_readiness.py`. The function is deliberately a readiness decision only: active membership and four allowlisted evidence-backed steps are required; the SOP acknowledgement names an exact revision; no membership activation or legal-compliance certification occurs. Source presence is not passing-test evidence while repository CI is red.

## Decision and next action
Do not add another onboarding capability or alter test discovery broadly while CI is red. Next engineering slice: inspect the first concrete backend sibling-import collection failure from the latest job log, then convert only that module/test pair to consistent `backend.*` package-qualified imports and add a focused import/collection regression. Do not add global `sys.path` mutation, blanket exclusions, or unrelated reservation/purchasing fixes in the same commit. Re-run the focused tests and exact repository CI on the resulting new head.

## Verification and constraints
- This increment ran no local tests and changed no executable code.
- Exact-head CI is **red** (runs 446 and 447); no passing test count is claimed.
- No live API exposure, deployment, external communications, payments, payroll, or real staff data.
- Synthetic data only; additional spend €0.
- `main` remains unchanged at `46115441ddb73212178a6d24f5e5cf832485b3e7`.
