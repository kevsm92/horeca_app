# 2026-12-19 18:00 — exact develop-head workforce CI blocker

## Scope
One bounded milestone: inspect the latest `develop` commit and its exact push workflow result before making further workforce changes. This is a verification/triage artifact only; no application behavior is changed.

## Source inspected
- Repository: `kevsm92/horeca_app`
- Branch: `develop`
- Exact head: `ad3cd8dd334966e2940cae83471e127370f66c06`
- Head message: `Test staff roster shift conflict validation`
- Parent: `e18729a30254438a3746ab80e3756c7b9d258d9a`
- Latest staff-roster files inspected: `staff_roster.py`, `tests/test_staff_roster.py`, `tests/test_roster_validation.py`, and `tests/test_roster_store.py`.
- Recent source already contains timezone-aware shift validation, duplicate-ID checks, same-staff overlap rejection, cross-midnight overlap coverage, venue separation, and revision-guarded roster persistence. This artifact does not claim those tests pass on CI.

## Exact-head workflow evidence
- Workflow: Python tests; push run number 522.
- Run ID: `50508090014`.
- Job: `python-tests`; job ID: `155846057349`.
- Checkout SHA in the job log matches the inspected head exactly.
- Conclusion: **failure** during test collection.
- Pytest reports `1296 items / 133 errors`; collection is interrupted after 6.72 seconds, exit code 2.
- Representative causes visible in the log:
  - Backend tests cannot import sibling modules (for example `break_correction_requests` and `horeca_outbox_retry_policy`).
  - Duplicate test module basenames collide between `prototypes/`, `backend/`, and repository root (for example `test_task_engine` and `test_reservation_availability`).
  - Root and prototype reservation modules resolve inconsistently, including an `Occupancy` import failure.
  - A purchasing import resolves a top-level `purchasing` module instead of the package.
- Workflow command is `python -m pytest --import-mode=prepend -vv --tb=long`. Its current comment says prepend avoids sibling import failures, but the observed exact-head run still has widespread import and module-identity failures.

## Decision and next safe action
Do not add another workforce feature or claim repository regression success while this exact-head CI gate is red. Next engineering increment should be a controlled pytest collection-layout repair: establish explicit package identities for colliding test trees and a deterministic import strategy for backend/prototype modules, then run a focused collection subset before the full suite. Avoid blanket test exclusions and broad runtime path mutation; preserve all tests.

## Verification and boundaries
- This is a diagnosis based on the exact GitHub Actions log, not a local reproduction.
- No local tests were run in this milestone.
- CI result: failed; 133 collection errors, 0 suite pass claim.
- No code, schema, runtime API, or production data changed.
- No deployment, external communications, payments, payroll submissions, or supplier orders.
- Synthetic data only; additional spend: €0.
- `main` observed at `46115441ddb73212178a6d24f5e5cf832485b3e7` and left untouched.
