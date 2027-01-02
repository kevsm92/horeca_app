# 2026-12-12 — Latest Python CI collection failure: evidence and safe repair plan

## Scope
One bounded integration-QA milestone: inspect the newest workflow run on the inspected `develop` head and convert its actual traceback into a non-destructive repair plan. No application behavior or tests were changed.

## Remote state inspected
- Repository: `kevsm92/horeca_app`
- `develop`: `294c43c23243f46d6db95a81d9037a70cefd93e9`
- `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7` (unchanged)
- Latest PR workflow for the develop head: run [48988947175](https://github.com/kevsm92/horeca_app/actions/runs/48988947175), job [150678774151](https://github.com/kevsm92/horeca_app/actions/runs/48988947175/job/150678774151)
- Result: failed at repository Python test collection; checkout, Python setup and pytest installation succeeded.

## Current observed causes
The current run's log confirms two classes of collection failure:
1. **Duplicate import basenames across directories.** Pytest imports one module (for example `test_workflow_dead_letter`) from `backend/`, then rejects the root-level file with the same basename as an import-file mismatch. The same pattern appears across `backend/`, `prototypes/`, `prototypes/reservations/`, `purchasing/`, and `tests/`.
2. **Top-level module/package collision.** `tests/test_purchase_drafts.py` imports `purchasing.purchase_drafts`, but Python resolves `purchasing` as a module rather than a package, producing `'purchasing' is not a package`.

The current run therefore remains red; the previous run's failure count must not be treated as a current count. No tests are reported as passing from this run.

## Safe repair sequence (next implementation work)
1. Reproduce in a clean Python 3.12 environment using the exact CI command and capture the complete current traceback.
2. Trial pytest's `--import-mode=importlib` in a disposable branch/environment. This may address duplicate test basenames, but is not assumed to fix the package collision.
3. Resolve the `purchasing` name collision deliberately: inspect all imports and the root-level `purchasing.py` plus `purchasing/` package before choosing a compatibility-preserving rename/package migration. Do not mask it with path hacks.
4. Add/adjust focused collection tests or CI diagnostics, then run the full suite. Do not exclude tests, narrow discovery, or accept a green partial run as repository-wide success.
5. Only after full collection and tests pass, resume the append-only kiosk break-event implementation described in `2026-12-12-break-event-domain-contract.md`.

## Safety and delivery decision
- No production endpoint, staff data, payroll output, camera, payment or external integration was touched.
- No deployment or spending.
- The append-only break contract remains a design-only dependency; scheduled breaks must never be treated as actual breaks, and unresolved intervals must not be auto-closed.
- This is evidence and a repair plan, not a code fix or a passing test result.
