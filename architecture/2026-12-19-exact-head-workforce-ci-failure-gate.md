# 2026-12-19 — exact-head workforce CI failure gate (hourly increment)

## Scope
One bounded verification milestone: establish the current automated-test gate after the latest break-correction boundary tests. No runtime, schema, or test behavior is changed in this increment.

## Source state inspected
- Repository: `kevsm92/horeca_app`
- Target branch: `develop`
- Exact head: `1b87992db2bdc7c8ae60127b15eeeb97624df0ba`
- Head commit: `test(workforce): cover break correction withdrawal boundaries`
- Previous commit: `1b4e48bb4960481c25483c9cb019324a09feb930`
- Stable branch observed: `main` at `46115441ddb73212178a6d24f5e5cf832485b3e7` (unchanged).

## Exact-head CI evidence
- Workflow: Python tests, run #513
- Run: https://github.com/kevsm92/horeca_app/actions/runs/50484752337
- Run head SHA matches the inspected develop head exactly.
- Job: `python-tests`, completed with **failure**.
- Checkout, Python setup, and test-runner installation succeeded.
- Step `Run repository Python tests` failed.
- The connector's job metadata does not expose pytest's stdout/stderr; therefore the failing test names, collection count, and exit detail are **not established in this record**. Do not infer them from earlier CI failures.

## Decision and next recovery action
The exact-head suite is red, so this milestone does not add another workforce feature or claim a passing regression baseline. Next action: obtain the run's actual test output through an authorized log-capable route, classify the first failure, and fix only one confirmed cause with a focused reproducer. Preserve all tests; do not skip collection, globally mutate `sys.path`, or mask package collisions.

Employee break self-service remains read-only and must continue to derive identity from a verified server session/membership binding. Kiosk-only punch creation remains separate. No mobile punches, real staff data, payroll, discipline, or public endpoint.

## Verification and boundaries
- Verified remote refs, exact head, latest commit, and exact-head workflow/job metadata.
- Automated tests: **failed** (workflow job conclusion); no local reproduction performed.
- No source tests were executed in this run.
- Synthetic data only; €0 additional spend.
- No external accounts, paid services, communications, live attendance, public deployment, or production data.
- `main` remains unchanged.
