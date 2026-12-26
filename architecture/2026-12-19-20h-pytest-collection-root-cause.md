# 2026-12-19 20:00 — exact-head pytest collection root-cause slice

## Milestone
Trace the current exact-head CI collection failure to its first repeatable import boundary. This is a focused diagnosis, not a runtime change.

## Verified source and CI
- Repository: kevsm92/horeca_app
- Branch: develop
- Exact checked-out SHA from workflow checkout: a1c240867a6512de0d35de4ed143e1128e76ce47
- Workflow: Python tests, run #508
- Run: https://github.com/kevsm92/horeca_app/actions/runs/50473561971
- Job: python-tests, ID 155739872987
- Command: python -m pytest --import-mode=prepend -vv --tb=long
- Result: 1,282 items collected and 133 collection errors; process exit 2. This is not a test assertion failure.

## First-error diagnosis
The first collection failure is backend/test_break_correction_requests.py importing break_correction_requests, which raises ModuleNotFoundError. The immediately following backend tests similarly fail to import sibling modules such as horeca_outbox_retry_policy, kitchen_allergen_gate, kitchen_expedite and kitchen_handoff_gate. This establishes that pytest's prepend mode is not putting the backend package directory on the import path for these legacy top-level sibling imports.

The same job also reports duplicate test module basenames across backend, prototypes, python/tests, root and tests (examples include test_task_engine.py and test_reservation_availability.py). These are a separate package-identity collision and should not be conflated with the initial sibling-import failures.

## Minimal safe repair sequence
1. Establish explicit package identity for backend and its test modules; convert sibling imports in backend tests to package-qualified imports (for example backend.break_correction_requests) where the source modules are importable as a package.
2. Establish explicit package identity for every colliding test tree; do not solve collisions by dropping tests.
3. Run focused collection of backend tests, then prototype, python/tests, root and tests subsets independently.
4. Run full repository collection and suite only after the focused subsets pass.
5. Keep application module imports package-qualified; do not add global sys.path mutation or blanket pytest exclusions.

## Decision
Do not add the qualification-renewal queue runtime projection in this increment. Its existing contract explicitly depends on a deterministic test-import baseline; adding more runtime code while 133 collection errors persist would make verification less reliable. Resume that feature immediately after the import repair is independently tested.

## Boundaries
No source/runtime/test behavior changed in this diagnostic. No local test was run. CI is verified failed at collection (1,282 collected / 133 errors / exit 2). Synthetic data only; €0 additional spend. No external communications, payments, payroll, public endpoint or deployment. main remains the reviewed baseline and was not targeted.
