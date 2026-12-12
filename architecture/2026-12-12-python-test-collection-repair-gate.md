# 2026-12-12 — Python test collection repair gate

## Decision and scope

One bounded integration-QA milestone: define the smallest safe repair gate for the verified pytest collection failure. This document does not alter application behavior or suppress tests.

Inspected source baseline: `develop` at `0ac2fb81b83e4112022a950d981898be2cc2faf5`. The current workflow installs pytest and invokes `python -m pytest -vv --tb=long`; no repository pytest configuration file was found at the root. The preceding diagnosis records 20 collection errors, including duplicate test basenames, a `purchasing` module/package collision, and stale roster/reservation imports.

## Required repair order

1. **Establish collection behavior before changing tests.** Trial `python -m pytest --import-mode=importlib --collect-only -q` on a disposable checkout. Record every remaining collection error. This mode is a candidate, not an assumed fix: it may expose absolute-import assumptions and does not repair missing symbols.
2. **Resolve package identity explicitly.** Inspect the `purchasing` directory and same-named modules. Select one canonical package path and add a focused import smoke test. Do not delete or rename tests to make collection pass.
3. **Reconcile stale public imports individually.** Verify the intended roster and reservation domain APIs from their implementation and call sites before restoring exports or correcting test imports. Preserve permission, tenant, capacity and concurrency assertions.
4. **Only then persist a root pytest configuration** if the importlib trial is clean enough and its effects on all test modules are understood. Keep the CI command explicit and reproducible.
5. **Gate completion on two levels:** (a) each previously colliding/import-failing module collects and its focused tests pass; (b) the complete repository suite passes on the exact pushed `develop` SHA. A collection-only success is not a test pass.

## Acceptance checklist

- [ ] All previously named duplicate-basename modules collect without import mismatch.
- [ ] `purchasing` resolves to the intended package in a clean Python 3.12 runner.
- [ ] Roster and reservation tests import supported symbols; no assertions are weakened or skipped.
- [ ] Focused authorization, venue-isolation, attendance-vs-schedule, reservation-capacity and concurrency tests pass.
- [ ] Full `python -m pytest -vv --tb=long` workflow is green on the exact candidate SHA.
- [ ] No test files are excluded, no errors are swallowed, and no synthetic fixture is represented as production data.

## Verification boundary

This milestone is a source-inspection/design artifact only. The GitHub Actions workflow and diagnosis were read; no local Python runtime is available in this execution, and no test command was run. Do not report the candidate command as successful until executed. No application code, workflow, tests, secrets, live services or external data were changed. Spending remains €0; `main` remains untouched.
