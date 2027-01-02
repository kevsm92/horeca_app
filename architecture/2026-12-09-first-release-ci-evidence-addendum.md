# 2026-12-09 — First-release CI evidence addendum

## Scope
Record the actual automated test execution attached to the inspected current `develop` head. This is a verification/evidence increment only; no application or workflow code was changed.

## Exact run
- Repository: `kevsm92/horeca_app`
- Branch/head: `develop` / `3057e85715809c00df27739d6bc902cc98513b74`
- Workflow: **Python tests**, run [48355449431](https://github.com/kevsm92/horeca_app/actions/runs/48355449431)
- Job: [python-tests](https://github.com/kevsm92/horeca_app/actions/runs/48355449431/job/148487266742), job ID `148487266742`
- Run window: 2026-12-09 16:56:52–16:57:05 UTC
- Runner: `ubuntu-latest`; configured Python: 3.12
- Exact test command from the checked-in workflow: `python -m pytest -q`
- Outcome: **failure**. Checkout, Python setup and pytest installation succeeded; the test step failed. No passing-test count is available from the job summary.

## Interpretation
This establishes a reproducible CI invocation and a current-head red result, but not a successful test baseline. The prior diagnosis at `architecture/2026-12-09-python-ci-failure-diagnosis.md` classifies a different earlier run's 20 collection errors. Do not assume those exact errors are identical on this head without the current job log. A targeted repair must first capture and compare this run's full log, then resolve import/package/test collection defects without weakening assertions.

## Release gate
No merge to `main`, public API exposure or deployment. Authentication, CSRF/origin protection, route authorization, server-derived venue isolation, secret hygiene, end-to-end React/Python verification and €0 hosting assurance remain unverified. Payments and integrations remain mock-only; synthetic data only.

## Branch and integrity
This addendum is intended for `develop` only. It records an observed failed CI run and does not claim tests passed. No external accounts, spending, production data, transactions, supplier orders or customer/staff communications were used.
