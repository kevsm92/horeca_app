# 2026-12-24 — Python CI import-path remediation

## Observed failure

The latest verified `develop` head before this change was `3c6aaf72e2226e5888835d37f480c685c7404cd9`. Its GitHub Actions Python test run #790 (run ID `51505893608`) completed with failure: pytest collected 1,406 tests and stopped with 138 collection errors. The sampled traceback shows `ModuleNotFoundError` for sibling modules such as `break_correction_requests`, `employee_shift_swap_offer`, and `kitchen_allergen_gate` imported by tests under `backend/`.

The workflow used `--import-mode=prepend`, but that mode does not guarantee that the `backend/` directory itself is on `sys.path` when tests are imported as the `backend` package. The test modules intentionally use top-level sibling imports.

## Bounded correction

Set workflow-level `PYTHONPATH` to include both `${{ github.workspace }}/backend` and the repository root. This preserves existing import statements and makes sibling backend modules resolvable without renaming or moving modules. No application runtime, endpoint, secrets, or production configuration changes.

## Verification gate

The PR's GitHub Actions run must collect and execute the full suite. This change is not considered resolved until the run on the PR head is green. If collection proceeds but tests fail, triage the first real assertion/runtime failure separately rather than weakening or excluding tests.

No test files are skipped, no fixtures are changed, and no dependencies beyond the existing pytest runner are added. Synthetic data only. No deployment, payment activation, external integrations, or spending.
