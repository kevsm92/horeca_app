# 2026-12-15 — First-release checkpoint: current-head CI provenance

## Scope
One bounded release-checkpoint increment: distinguish the newest branch head from the commit actually exercised by the latest retrieved Python Actions run. This is provenance reconciliation only; no source or test result is inferred.

## Verified Git references
- Repository: `kevsm92/horeca_app`
- `develop` at inspection: `730bc6add472d0dd7a965988220ef0da82cefa3c` (message: `docs: record exact run 303 CI failure triage`).
- Its parent: `cde83e56f50c43a03107c074f0c7717a1227fe68`.
- `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7`.
- The latest retrieved Python workflow run is [run 303](https://github.com/kevsm92/horeca_app/actions/runs/49460090022), job [152254722487](https://github.com/kevsm92/horeca_app/actions/runs/49460090022/job/152254722487), conclusion **failure**. GitHub job metadata confirms it checked out `cde83e56...`, the parent of current `develop`, not `730bc6a...`.
- Job setup, checkout, Python setup and pytest installation succeeded; the repository Python test step failed.
- The exact run-303 job-log endpoint was not retrievable through the available GitHub read interface (request rejected as an unsupported URL). No pytest stderr/stdout or failing test count is available.

## CI configuration inspected
`.github/workflows/python-tests.yml` runs on pushes to `develop`/`main`, pull requests to those branches, and manual dispatch. It uses Python 3.12, installs pytest, then runs:
`python -m pytest --import-mode=importlib -vv --tb=long`.
This establishes the configured command, not its local reproducibility or the cause of the remote failure.

## Release gate decision
**NO-GO; remain offline/local.** There is no verified successful CI run for the current `develop` head in the evidence retrieved during this checkpoint. The parent-commit run is red and its precise failure remains unknown. Do not treat the documentation-only descendant commit as a test fix or as validated by run 303.

Also unverified: authenticated Python HTTP boundary, server-derived venue context and full RBAC, CSRF/session/origin defenses, secret hygiene, React/Python end-to-end integration, privacy/retention, backup/restore, and truly free non-metered/card-free hosting. No public backend or deployment.

## Next bounded dependencies
1. Retrieve the run-303 log through an authorized GitHub Actions log interface, then diagnose the exact failure at `cde83e56...` before changing code.
2. Run the same pytest command on the exact current `develop` head in a reproducible environment and publish a fresh CI result.
3. Continue the workforce foundation from 2026-12-16; preserve kiosk-only punches, fictional records, employee transparency and privacy.
4. Keep issue #4 roster/dashboard and issue #5 sales widgets open until their verified source, auth and acceptance gates are met. Do not invent sales or live operational data.

## Restrictions and change record
Synthetic data only; €0 additional spend. No external account, credential, service, payment activation, transaction, supplier order, customer/staff communication, subscription, trial, billing change, or deployment. This increment changes documentation only on `develop`; `main` remains untouched. It is not a test pass, security certification or release approval.
