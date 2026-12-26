# 2026-12-18 — workforce CI collection failure: exact log diagnosis

## Scope
One bounded verification milestone: retrieve and classify the actual GitHub Actions output for the latest previously documented workforce gate. No runtime source or test behavior is changed.

## Source and CI evidence
- Repository: `kevsm92/horeca_app`
- Target branch: `develop`
- Exact checked-out commit in the job: `98a5b4c15192f1290ed3c503fe9c936ae0e5d0e6`
- Workflow run: [442](https://github.com/kevsm92/horeca_app/actions/runs/50197995479)
- Job: [python-tests](https://github.com/kevsm92/horeca_app/actions/runs/50197995479/job/154811862199)
- Runtime: CPython 3.12.16, pytest 9.2.0
- Exact command: `python -m pytest --import-mode=prepend -vv --tb=long`

## Verified result
Pytest collected 1,273 items and stopped with **133 collection errors** in 8.43 seconds. The command exited with status 2. This is a collection failure, not 133 failed assertions.

The output confirms several distinct failure classes:

1. **Backend package imports are unresolved.** Tests under `backend/` import sibling modules as top-level names (for example `from break_correction_requests import ...`), but pytest's root-level import context does not put `backend/` on the module search path.
2. **Duplicate test basenames collide.** Pytest imports same-named test modules from different source roots (notably root, `prototypes/`, `backend/`, and `tests/`) and reports import-file mismatches.
3. **Top-level module shadowing/package identity conflicts occur.** Example: `tests/test_purchase_drafts.py` cannot import `purchasing.purchase_drafts` because a non-package `purchasing` module has already been imported.
4. **There are genuine stale/mismatched domain imports beyond path setup.** Example: root `test_reservation_changes.py` imports `Occupancy` from `prototypes/reservations/reservation_availability.py`, where that symbol is absent.

## Safe remediation order
- Do not add a repository-wide `sys.path` mutation or broad pytest exclusions; either could mask package-boundary defects.
- Establish explicit package identity for each source root and use package-qualified imports for backend tests/modules.
- Give colliding test modules package context (or unique module names) so collection is deterministic.
- Repair the reservation symbol contract as a separate domain-level change after import identity is stable.
- Keep each repair small and run the affected focused tests before the full suite.

## Workforce impact
The employee break self-service projection and correction-request tests cannot be treated as CI-verified while the repository-wide collection command fails. No workforce feature should be declared release-ready on the basis of source presence alone. Preserve the kiosk-only punch boundary, immutable source-event provenance, manager review, and no self-approval.

## Next dependency
The next engineering increment should address one narrow import boundary: convert the backend test package and its sibling imports to a consistent package-qualified form, with focused tests proving both direct module import and pytest collection. Avoid mixing this with reservation, purchasing, prototype, or frontend fixes.

## Release and cost guardrails
- No executable code changed in this diagnostic increment.
- No tests were executed locally; the verified CI result above is the only test evidence.
- No public API or deployment is authorized by this evidence.
- Synthetic data only; no real staff/customer data, payroll, punches, external messages, or transactions.
- Additional spend: €0.
- `main` remains unchanged at `46115441ddb73212178a6d24f5e5cf832485b3e7`.
