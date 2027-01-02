# 2026-12-14 — exact latest-head CI failure evidence

## Scope
One bounded deployment-readiness increment: inspect the two Actions runs attached to the exact current `develop` head and retrieve the push job log. Read-only diagnosis; no workflow rerun, source modification, hosting action or deployment.

## Refs
- Repository: `kevsm92/horeca_app`
- `develop`: `a6ba57be23d475d7891f80d524037e6756150429`
- `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7` (unchanged)
- PR #1: open and unmerged, base `main`.

## Exact-head CI results
Both runs target the exact develop SHA above:
- Push run [49315399756](https://github.com/kevsm92/horeca_app/actions/runs/49315399756), run 281: completed, failure.
- PR run [49315419323](https://github.com/kevsm92/horeca_app/actions/runs/49315419323), run 282: completed, failure.
- Push job [151743925287](https://github.com/kevsm92/horeca_app/actions/runs/49315399756/job/151743925287): checkout, Python 3.12 setup and pytest installation succeeded; repository test step failed.

## Newly retrieved failure detail
The push job log reports **20 pytest collection errors in 2.20 seconds**, exit code 2. The suite did not reach normal assertion execution. Confirmed examples:
- Duplicate test-module import collisions across root, `backend/`, `prototypes/`, `prototypes/reservations/`, `prototypes/recipes/`, `purchasing/` and `tests/`. Pytest reports imported module/file mismatches for names including `test_menu_catalog`, `test_menu_http`, `test_reservation_availability`, `test_task_engine`, `test_workflow_outbox`, `test_roster_publish` and `test_sqlite_capacity_guards`.
- Package shadowing: `tests/test_purchase_drafts.py` cannot import `purchasing.purchase_drafts` because `purchasing` resolves as a non-package module.
- Other package/import errors are included in the 20-error summary; this record does not reinterpret collection errors as failed assertions.

## Deployment decision
**NO-GO.** Keep the application offline/local and synthetic-data-only. Do not expose a Python backend or publish a static demo from this candidate. Authentication/session lifecycle, CSRF/origin enforcement, complete route authorization, tenant-isolation negative tests, secret hygiene, operational privacy/retention and a genuinely €0 card-free/non-metered/no-overage hosting route remain unverified.

## Focused remediation order
1. Define an explicit pytest collection/package strategy; use unambiguous package boundaries or importlib collection where suitable. Do not exclude tests to make CI green.
2. Resolve `purchasing` module/package shadowing and preserve its intended import API.
3. Re-run collection, then affected focused groups, then the full suite; capture exact counts.
4. Reassess deployment only after reproducible green tests and independent evidence for every security, privacy and cost gate.

## Restrictions and verification
No tests passed in this run; no local tests were run. This increment inspected GitHub refs, Actions run/job metadata and the decoded push job log. No workflow rerun, hosting selection, account/credential/billing change, deployment, payment activation, real transaction, supplier order, customer communication or production data use occurred. €0 and synthetic-data constraints remain binding. This is not a security certification or compliance attestation.

**Outcome:** exact-head CI failure is now characterized; deployment remains blocked; `main` untouched.
