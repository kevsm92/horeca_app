# 2026-12-14 — Roster test import-contract blocker (exact-head CI)

## Scope
One narrowly scoped deployment-readiness follow-up: isolate the roster-specific import failure from the latest exact-head Python CI log. This is diagnosis only; no source or test was modified.

## Verified refs
- Repository: `kevsm92/horeca_app`
- `develop`: `a6ba57be23d475d7891f80d524037e6756150429`
- `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7` (unchanged)
- Open integration PR: #1, `develop` → `main`, unmerged.
- Push workflow run #281: [49315399756](https://github.com/kevsm92/horeca_app/actions/runs/49315399756)
- Failing job: [151743925287](https://github.com/kevsm92/horeca_app/actions/runs/49315399756/job/151743925287)

## Newly isolated roster contract defect
The job checked out the exact `develop` SHA above, installed Python 3.12.16 and pytest 9.2.0, then invoked `python -m pytest -vv --tb=long`.

Pytest reported **1,732 items collected / 20 collection errors**. Among those errors:
- `prototypes/test_roster_week.py` imports `weekly_roster, RosterAccessError` from `roster_week`.
- Python resolved `roster_week` to `backend/roster_week.py`.
- That module does not export `RosterAccessError`, so collection stopped with `ImportError: cannot import name 'RosterAccessError'`.

This is a test-to-domain import contract mismatch (or stale prototype test), not evidence that the roster authorization behavior itself passed or failed. Before changing either side, inspect the backend module's public contract and the prototype test's intended API. Preserve the existing authorization semantics; do not add a dummy exception solely to silence collection.

The same job also confirms the independent package collision: `purchasing/test_po_draft_lines.py` cannot import `purchasing.po_draft_lines` because `purchasing` resolves as a non-package module. Duplicate test basenames elsewhere also produce import-file mismatches. These are separate collection blockers and should not be hidden by excluding tests.

## Test interpretation
- CI setup and test-runner installation: passed.
- Pytest collection: failed with 20 errors.
- Assertion execution: not established; no passing-test count is claimed.
- No local tests were run in this increment.

## Next safe remediation
1. Inspect `backend/roster_week.py` and the prototype's intended `RosterAccessError` contract.
2. Align the test import with the actual public API, or add a real, documented domain exception only if the implementation genuinely requires it; cover the intended access-denial behavior with a focused test.
3. Separately repair the `purchasing` package/module shadowing and duplicate test import strategy.
4. Verify collection first, then affected roster tests, then the complete suite. Do not mask errors by dropping tests.

## Release and cost decision
**Deployment remains NO-GO.** No backend exposure, static publication, hosting selection, account/credential creation, card, subscription, trial, billing change, or paid/metered service. Keep the application offline/local and synthetic-data-only until CI and the independent authentication, CSRF/origin, route authorization, tenant-isolation, secret-hygiene, privacy/retention and zero-cost hosting gates are verified.

No payment provider activation, real transactions, supplier orders, guest/staff communications or production data were used. This is an engineering diagnosis, not a security certification or compliance attestation.

**Outcome:** one additional roster-specific CI blocker isolated; no source behavior changed; `main` untouched.
