# 2026-12-15 — Exact latest-head CI collection evidence

## Scope
One bounded release-gate increment: inspect the newest Python Actions run after the latest `develop` checkpoint commit. This updates evidence only; it does not repeat the roster contract review or change application code.

## Exact refs and workflow evidence
- Repository: `kevsm92/horeca_app`.
- Inspected `develop` head: `96eafaf01a3cb5301f9583c502ee72115a5b9295` (commit message: `docs: record evidence-based first release checkpoint`).
- Inspected `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7`.
- Workflow: `.github/workflows/python-tests.yml`; Python 3.12; installs pytest, then runs `python -m pytest --import-mode=importlib -vv --tb=long`.
- Newest run for this exact head: Actions run #298, ID `49434190190`, pull-request event, completed 2026-12-15 01:00 UTC with conclusion `failure`.
- Matching push run #297, ID `49434184477`, also failed on the same head.
- Job ID `152166800944`: setup, checkout, Python setup and pytest installation succeeded; the repository test collection step failed.
- Retrieved job log ends with **177 errors during collection in 7.32s**, pytest interrupted, process exit code 2. The output lists broad failures across backend, prototypes, python and reference test modules. This is a collection-stage failure, not 177 failed behavioral assertions. No assertion pass count is established.

## Interpretation and safe next action
The newest run confirms the collection gate remains unresolved on the latest `develop` head; the earlier diagnosis has not been superseded by a green run. Do not mask the issue by excluding test directories, narrowing discovery, adding broad `sys.path` mutations, or weakening tests. Next engineering slice should identify one representative import failure from the full log, trace its module/package layout, and choose a consistent package-qualified import strategy. Then run a narrowly scoped collection/test command before attempting the complete suite. Keep the separately identified stale roster prototype test/API mismatch distinct from the repository-wide collection failure.

## Release and safety decision
- PR #1 (`develop` → `main`) remains open and unmerged.
- No merge, deployment, external service, or public backend is authorized by this evidence.
- Remain offline/local: authenticated application/session and CSRF/origin gates, complete tenant/RBAC proof, secrets/privacy review, full reproducible green CI, React/Python end-to-end verification, and verified €0 no-card/non-metered hosting are still outstanding.
- Synthetic data only. No real staff/guest data, transactions, supplier orders, communications, activated payment providers, paid/metered services, external accounts, or billing changes.

## Verification limits
Verified remotely from GitHub branch metadata, Actions run/job metadata, workflow source, and decoded job log. No local checkout, Python command, behavioral test, secret scan, React build, or end-to-end test was run in this increment. This document makes no claim that code or tests passed.

**Outcome:** latest-head CI failure classified and recorded; `main` unchanged.
