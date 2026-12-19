# 2026-12-18 — exact-head workforce CI execution gate (hourly increment)

## Scope
One bounded verification task: inspect the newest develop head and determine whether the evidence-aware onboarding readiness increment has a passing automated-test gate. No runtime behavior is changed.

## Exact source state
- Repository: `kevsm92/horeca_app`
- Target branch: `develop`
- Inspected head: `98a5b4c15192f1290ed3c503fe9c936ae0e5d0e6`
- Head commit message: `feat(workforce): add evidence-aware onboarding readiness gate`
- Parent: `eb8085795a0dee78f60cc2f8e890e8f9dfe13a53`
- The latest change adds `backend/staff_onboarding_readiness.py` and six unittest cases in `backend/test_staff_onboarding_readiness.py`.

## Exact-head CI result
- Actions workflow: Python tests
- Run: [run 442](https://github.com/kevsm92/horeca_app/actions/runs/50197995479)
- Run ID: `50197995479`
- Job: [python-tests](https://github.com/kevsm92/horeca_app/actions/runs/50197995479/job/154811862199)
- Job ID: `154811862199`
- Head SHA matches the inspected develop head.
- Conclusion: **failure**.
- Checkout, Python setup, test-runner installation, and job setup completed successfully.
- The step `Run repository Python tests` failed; post-setup steps were skipped or completed as expected.
- The connector exposed job-step metadata but not the failing step's stdout/stderr. Therefore the exact assertion/import failure and failing test count are **unknown**, not inferred.

## Decision
Do not add another workforce feature or claim regression coverage while the current exact-head test workflow is red. Do not paper over the failure with test exclusions, broad `sys.path` changes, or unverified package renames.

The new readiness function is a pure gate: it requires an active same-venue membership, all four allowlisted onboarding steps, record and actor identifiers, timezone-aware timestamps, and an exact SOP revision for acknowledgement. It explicitly does not activate membership or certify legal compliance. Its six unit tests exist in source, but this run does not establish that they passed.

## Next dependency
Retrieve the failed job's actual test output from the GitHub Actions run (the job metadata endpoint alone is insufficient), classify the first concrete failure, reproduce it using the workflow's Python 3.12/pytest environment, and repair only the implicated import/test boundary. Then run the focused onboarding tests and the exact full CI command on a new develop head before continuing onboarding implementation.

## Constraints and release status
- No executable source or tests changed in this increment.
- No local tests were run; no passing test result is claimed.
- Synthetic records only; no real staff accounts, invitations, external communications, payroll, or mobile punches.
- No public endpoint, deployment, external account, paid/metered service, or billing change.
- Additional spend: €0.
- `main` was inspected and remains unchanged at `46115441ddb73212178a6d24f5e5cf832485b3e7`.
