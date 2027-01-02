# 2026-12-08 — Minimal Python CI workflow

## Scope

Added a GitHub Actions workflow for reproducible Python test execution on pushes and pull requests targeting `develop` or `main`. It also supports manual dispatch. The workflow is intentionally test-only.

## Workflow contract

- Ubuntu hosted runner; Python 3.12.
- Read-only repository token permission.
- Installs only pytest as the test runner; no application packages, secrets, deployment credentials, services, or external integrations are configured.
- Executes `python -m pytest -q` from the repository root, allowing pytest's default discovery to find the root-level `test_*.py` modules and tests under `tests/`.
- A 10-minute job timeout bounds runner usage.

## Verification status

The workflow definition is committed to `develop`. This authoring operation does not execute GitHub Actions. A successful run and its exact tested commit SHA remain pending until GitHub reports a completed workflow run. No local test result is claimed in this increment.

## Safety and cost

No deployment job, cache, artifact upload, external service, repository secret, account, billing setting, or production data is used. GitHub-hosted runner usage is subject to the repository/account's applicable free allowance; no paid allowance or billing change is authorized. If the free allowance is unavailable, the workflow may fail to start; do not enable paid usage.

`main` was not modified.
