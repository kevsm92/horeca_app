# 2026-12-17 — workforce feature gate: exact CI collection failure evidence

## Scope
One bounded diagnostic milestone: retrieve the actual failed Python Actions job log needed to decide whether employee break self-service can safely proceed. This is not a feature implementation and does not claim a green test baseline.

## Repository and evidence
- Repository: `kevsm92/horeca_app`
- Target branch: `develop`
- Inspected workforce baseline SHA recorded in the existing projection contract: `259de45069e4de2fe868c6b4e1a9eeddd5f3c3b6`
- Workflow: Python tests
- Actions run: [run #384](https://github.com/kevsm92/horeca_app/actions/runs/49916280013)
- Job: `python-tests`, job ID `153842730706`
- Environment: CPython 3.12.16; pytest 9.2.0
- Exact command from workflow: `python -m pytest --import-mode=prepend -vv --tb=long`
- Outcome: failed during collection; 20 collection errors, exit code 2. No test assertions ran to completion.

## Newly retrieved concrete failure classes
1. **Duplicate test basenames across source roots**: pytest imported a module from `backend/` or `prototypes/` while collecting a same-named root or `tests/` file. Explicit examples in the log include `test_workflow_dead_letter`, `test_workflow_outbox`, `test_workflow_task_trigger`, `test_manager_operational_metrics_wsgi`, `test_roster_publish`, and `test_sqlite_capacity_guards`.
2. **Namespace/package shadowing**: `tests/test_purchase_drafts.py` cannot import `purchasing.purchase_drafts` because `purchasing` resolves as a non-package module.
3. **Prototype/test collisions**: the collector reports mismatches for menu, roster, SOP acknowledgement, reservation and purchasing tests, including collisions between `prototypes/`, nested prototype packages and `tests/`.

The workflow explicitly uses prepend import mode because importlib mode previously omitted sibling source roots. The evidence now shows that prepend mode itself is not sufficient while duplicate basenames and ambiguous package identities remain.

## Decision for workforce work
Do not add the pending break-event projection to `staff_self_service_projection.py` yet. The domain contract is already specified, but the current repository-wide test gate is red. Do not paper over this by excluding tests, globally mutating `sys.path`, or changing the import mode without a complete import graph.

The next repair should be a single source-root/package-identity slice:
- inspect all copies of one colliding basename and their import dependencies;
- establish explicit package identity for the intended source package;
- update only proven ambiguous imports;
- collect both formerly colliding test paths and run their behavior tests;
- then rerun the exact repository command and require zero collection errors before workforce projection implementation.

## Safety and status
No application code, schema, runtime endpoint, attendance record, staff identity or punch flow changed. No mobile punches, payroll, staff communications, public endpoint, deployment, paid service or real data. Synthetic data only. Additional spend: €0. `main` remains unchanged. This diagnostic is not release approval or legal-compliance certification.
