# Python CI collection failure triage — 2026-12-24

Status: verified diagnosis; remediation intentionally not applied in this increment.
Repository: kevsm92/horeca_app
Observed develop head: 475a01b16bae05e2826b2d62a2069758b1c26fd4
Workflow: Python tests, run 51609439011, job 159517752587
Command: `python -m pytest --import-mode=prepend -vv --tb=long`

## Verified result

- Pytest 9.2.0 on Python 3.12.16 started successfully.
- Collection discovered 1,439 test items but terminated with **138 collection errors** in 9.70 seconds.
- No test bodies ran; therefore this is a collection failure, not evidence that 1,439 tests failed.
- Workflow conclusion: failure, exit code 2.

## Failure classes visible in the job log

1. **Import roots are not configured consistently.** Tests under `backend/` import sibling modules as top-level names (for example `break_correction_requests`), but those modules are not importable from the repository root in the current runner invocation.
2. **Duplicate test module basenames collide.** Pytest imports a module from `prototypes/` and then encounters another file with the same basename at repository root or under `tests/`, producing import-file-mismatch errors. Examples include `test_task_engine`, `test_purchasing`, `test_receiving`, and `test_reservation_availability`.
3. **Package layout is ambiguous.** One failure resolves `purchasing` as a non-package module, so `purchasing.purchase_drafts` cannot be imported.
4. **There are genuine stale/mismatched imports as well.** `reservation_changes` requests `Occupancy` from `reservation_availability`, but the resolved module does not export that name.

These are multiple distinct causes. Changing only pytest's import mode is not a verified fix and may expose additional missing-import-root failures.

## Safe remediation sequence

1. Add an explicit pytest configuration with deliberate test discovery roots and package boundaries; do not silently exclude existing tests.
2. Resolve duplicate test module names by making test directories importable packages with unique module identities, or rename conflicting test modules with a documented migration.
3. Declare explicit import roots/package structure for `backend`, `prototypes`, and `purchasing`; prefer package-qualified imports over ambient top-level imports.
4. Fix the reservation `Occupancy` contract mismatch at its source, after inspecting both producer and consumer definitions.
5. Run narrow affected test groups first, then the full suite. Require collection to complete with zero errors before interpreting pass/fail counts.

## Immediate guardrails

- Do not weaken assertions, delete tests, or narrow CI to a green subset as a substitute for fixing imports.
- Do not change runtime behaviour or application dependencies in a collection-only remediation.
- Preserve the existing `develop`/ `main` branch policy; do not modify `main`.
- Until collection is repaired, new feature work must run focused tests independently where a verified local environment is available. If that cannot be done, do not claim tests passed or expose a new route.
- No public deployment, real staff data, payroll actions, external notifications, or spending is authorized by this triage.

## Next bounded task

Inspect the workflow YAML and repository package/test directory structure, then implement the smallest pytest configuration/package-boundary fix that removes the duplicate-module collisions without suppressing tests. Re-run the affected collection set and record exact counts before proceeding to application-level feature work.
