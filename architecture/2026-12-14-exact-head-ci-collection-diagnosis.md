# 2026-12-14 — Exact-head CI collection diagnosis (hourly increment)

## Scope
Read-only inspection of the Python Actions run attached to the exact current `develop` head. This extends earlier CI notes by verifying the newest run's actual job log; it does not change application code or rerun CI.

## Refs and run
- Repository: `kevsm92/horeca_app`
- Inspected `develop` before this record: `3699072f2568e60bffc7f79f69b4147c424440c1`.
- `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7`; unchanged.
- Exact-head push run: [49216784688](https://github.com/kevsm92/horeca_app/actions/runs/49216784688), completed with conclusion **failure**.
- Job `python-tests`: ID `151408957360`; checkout, Python setup and test-runner installation succeeded; repository test step failed.

## Verified failure
The job log reports **20 pytest collection errors in 1.34 seconds**, then exits with code 2. This is a collection/import failure, not 20 assertion failures and not a measured count of passing tests.

The latest log confirms:
- Duplicate test basenames are imported from root, `backend/`, `prototypes/` and `tests/`, causing pytest's “import file mismatch” errors. Examples include menu catalog, menu HTTP, reservation availability, task engine, workflow dead-letter/outbox/task-trigger, manager metrics WSGI, roster publish and SQLite capacity guard modules.
- `tests/test_purchase_drafts.py` cannot import `purchasing.purchase_drafts`: Python reports `purchasing` is not a package.
- The collection summary names 20 affected modules/files; the full run log is authoritative for the detailed traceback.

## Remediation order
1. Define explicit package boundaries for test directories and resolve the `purchasing` module/package shadowing.
2. Select a deliberate pytest import mode/configuration compatible with existing layouts; do not hide tests or merely delete caches to mask basename collisions.
3. Re-run collection and verify that every intended test module is collected exactly once.
4. Only then run affected focused tests and the complete suite; preserve raw CI evidence and counts.

## Release decision and safeguards
**NO-GO: do not deploy backend or static demo from this state.** CI is red, and previously documented security/privacy/cost gates remain unverified (session lifecycle, CSRF/origin enforcement, deny-by-default authorization, tenant-isolation negative tests, secret hygiene, retention/access controls, and genuinely no-card/non-metered/no-overage hosting).

No code, workflow, branch protection, hosting, account or billing changes were made. No local test was run and no test is claimed passing. €0 additional spend; synthetic data only; no real transactions, communications, supplier orders, credentials or public endpoint exposure.

**Outcome:** exact-head failure diagnosis verified; next useful engineering increment is a narrowly scoped pytest package/import remediation on `develop`. `main` remains untouched.
