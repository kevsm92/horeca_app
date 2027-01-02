# 2026-12-17 — exact-head CI collection failure triage (hourly increment)

## Scope
One bounded workforce-foundation prerequisite: capture the actual failing collection evidence for the current develop head, replacing the earlier generic import-collision hypothesis with actionable, observed failure classes. No runtime or test behavior is changed.

## Exact source and workflow evidence
- Repository: `kevsm92/horeca_app`
- Branch/head: `develop` / `846f95ce09611a0e322d4de6006c1bdbbacfab2c`
- Exact-head GitHub Actions run: [Python tests #396](https://github.com/kevsm92/horeca_app/actions/runs/49972873173)
- Python: CPython 3.12.16; pytest 9.2.0
- Command: `python -m pytest --import-mode=prepend -vv --tb=long`
- Collection: 1,770 items discovered, 20 collection errors; process exit 2. Checkout, interpreter setup and pytest installation succeeded.

## Observed failure classes

### A. Duplicate test module names imported from another source root
Pytest's prepend import mode resolves top-level test modules to another file with the same basename. Examples:
- `prototypes/recipes/test_recipe_allergen_review.py` resolves to `prototypes/menu/test_recipe_allergen_review.py`.
- `prototypes/test_menu_catalog.py` resolves to `prototypes/menu/test_menu_catalog.py`.
- Root `test_menu_catalog.py` and `test_menu_http.py` resolve to their `prototypes/menu` counterparts.
- Root reservation/task/workflow tests collide with prototype/backend tests.
- `tests/test_manager_operational_metrics_wsgi.py`, `tests/test_roster_publish.py`, and `tests/test_sqlite_capacity_guards.py` collide with same-basename backend test modules.

**Remediation direction:** give each test tree stable package identity (including nested test directories) or rename colliding modules uniquely. Do not blanket-exclude tests.

### B. Ambiguous top-level implementation imports select the wrong module
- `prototypes/test_roster_week.py` imports `RosterAccessError` from `backend/roster_week.py`, where that symbol is absent; intended prototype module is shadowed.
- `test_reservation_changes.py` imports an `Occupancy` symbol from `prototypes/reservations/reservation_availability.py`, where it is absent.

**Remediation direction:** replace ambiguous imports in the affected bounded slice with explicit package-qualified imports after adding package markers and checking relative imports/cycles. Avoid global `sys.path` mutation.

### C. Package identity missing or shadowed
- `purchasing/test_po_draft_lines.py`: `purchasing` is not a package.
- `tests/test_purchase_drafts.py`: `purchasing` resolves to a non-package module, so `purchasing.purchase_drafts` cannot load.

**Remediation direction:** inspect `purchasing/` and root `purchasing.py`; establish an unambiguous package namespace and update consumers deliberately. Do not delete/rename the root module without dependency inventory.

## Prioritized recovery sequence
1. Inspect and package the test directories implicated in class A, first `prototypes/menu` and `prototypes/recipes`; add a focused collection check that proves both same-basename modules can be collected independently.
2. Establish explicit package identity for `purchasing/` and resolve the root module/package collision with a consumer inventory.
3. Convert the roster prototype test to an explicit prototype import and run that focused test.
4. Convert reservation change imports to explicit prototype imports and run the focused reservation suite.
5. Run the exact CI command at the resulting develop head; only then resume workforce projection implementation.

## Workforce impact and guardrails
The pending employee break self-service read projection remains blocked. Its approved contract is read-only, own-employee/own-venue, server-bound identity, strict event allowlist, timezone-aware factual events, and unresolved unmatched starts. Kiosk-only punch creation remains separate. No mobile punches, real staff data, payroll, discipline, or public endpoint is introduced.

## Verification and delivery
- This is a source-backed CI diagnosis, not a test fix.
- Verified Actions result: **1,770 discovered / 20 collection errors / exit 2**.
- No local tests were run and no passing tests are claimed.
- Synthetic data only; €0 additional spend.
- No production endpoint, deployment, external account, customer communication or live attendance operation.
- `main` remains unchanged.
