# 2026-12-15 — Exact-head CI run 318: collection error inventory

## Scope
One bounded first-release checkpoint increment: classify every reported collection exception from the newest develop Actions run. Remote evidence inventory only; no source or workflow behavior is changed.

## Exact refs
- Repository: kevsm92/horeca_app
- Branch: develop
- Exact head: 12dd2918a7491d1380b5d1152fa2fff8d20090c0
- Workflow run #318, ID 49534282779: https://github.com/kevsm92/horeca_app/actions/runs/49534282779 — pull-request event, completed 2026-12-15 11:56:18 UTC, failure.
- Job ID 152506371319: https://github.com/kevsm92/horeca_app/actions/runs/49534282779/job/152506371319
- Command: python -m pytest --import-mode=importlib -vv --tb=long, Python 3.12.
- Pytest reached collection and reported 951 items / 177 collection errors, exit code 2.
- Setup, checkout, Python setup and pytest installation succeeded; the repository test command failed.

## Complete exception-class inventory
The decoded job log contains exactly 177 terminal pytest exception lines for the 177 collection errors. All 177 are ModuleNotFoundError. No other terminal exception class, assertion failure or runtime test failure appears in those exception lines.

Representative failures include backend/test_break_correction_requests.py importing break_correction_requests, backend/test_kitchen_allergen_gate.py importing kitchen_allergen_gate, and backend/test_manager_working_now.py importing manager_working_now as top-level modules although the source modules reside under backend/. The pattern recurs across manager dashboard, roster, kitchen, staff and workflow tests. Prototype test collections also contain unresolved top-level imports; map those independently.

## Configuration cross-check
Inspected .github/workflows/python-tests.yml at this exact head. It invokes pytest from repository root with importlib mode, but does not install a backend package or configure a backend import root. Remote path checks found no backend/__init__.py, root pytest.ini or root pyproject.toml.

The evidence makes an import-root/package-layout mismatch a high-confidence common cause of this run's collection failure. It does not justify blanket path mutation: multiple source roots (backend, prototypes, python, reference) and possible same-named modules require an explicit collision-aware design.

## Remediation decision
Do not hide failures by excluding test directories, narrowing discovery, adding speculative shims, or injecting a broad sys.path mutation. Next code increment: inventory duplicate module basenames and imports by source root; choose an explicit package boundary and convert imports consistently in one bounded slice; run focused collection/tests for that slice; then proceed by package area before full collection and the complete suite.

The separately recorded stale prototypes/test_roster_week.py API mismatch remains an independent contract issue. A package import fix must not pretend its authorization expectations match the pure backend projection.

## Release gate and restrictions
NO-GO; remain offline/local. CI is red at the exact current head. No public backend, deployment, static publication, live integration or external account is authorized. Authentication/session, CSRF/origin defenses, complete route authorization and tenant isolation, secret/privacy review, React/Python end-to-end verification, and verified genuinely free non-metered/card-free hosting remain release gates.

Synthetic data only; €0 additional spend. No real staff/guest data, payments, supplier orders, customer communications, activated providers, subscriptions, trials, billing changes or paid/metered services. No local checkout or local test execution occurred in this increment.

## Outcome
Exact-head failure classified: 177/177 collection errors are unresolved module imports. This is not a test pass. main remains unchanged at 46115441ddb73212178a6d24f5e5cf832485b3e7.