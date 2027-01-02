# 2026-12-09 — Issue #4 checkpoint reconciliation

## Scope
One bounded first-release checkpoint increment: reconcile the manager dashboard/weekly roster backlog against the live GitHub issue and the current repository evidence. This is a status/backlog record only; no application code or UI was changed.

## Live issue state
- Issue: [#4 — Manager dashboard: live operational statistics and weekly staff roster](https://github.com/kevsm92/horeca_app/issues/4)
- Observed state: **open**
- Observed project status: **Backlog**
- Updated: 2026-11-26T18:27:14Z
- No issue comments, assignees, milestone, or sub-issues were present in the inspected issue response.

## Acceptance criteria still treated as gates
1. KPI values must be sourced from verified venue data; scheduled staff must not imply actual presence; unavailable must not be rendered as zero; order value must not be described as captured revenue.
2. KPI source timestamps, stale/empty/forbidden/mock states and conservative refresh behaviour must remain explicit.
3. Time-series charts need an equivalent accessible data table and must not invent historical values.
4. Weekly roster must preserve Mon–Sun semantics, venue timezone, cross-midnight and multiple shifts, and distinguish Off/no shift/unknown; small-screen and keyboard access remain required.
5. Manager create/edit/publish requires server-side authorization, venue derivation, revision conflict checks, overlap validation and audit provenance.
6. Python API authentication, CSRF/origin protection, route authorization, tenant isolation and end-to-end React/Python verification remain prerequisites to any public exposure.

## Current evidence and limitations
The current `develop` tree contains Python roster store/revision/publish/read and operational-statistics modules/tests, plus a private WSGI metrics adapter. The repository README explicitly says there is no public HTTP endpoint for the KPI slice and that authentication, RBAC, venue resolution and live source adapters remain release-gated. Presence is to be based on actual clock-in records, not scheduled shifts.

The latest checkpoint evidence records Python Actions run [48367875127](https://github.com/kevsm92/horeca_app/actions/runs/48367875127) on commit `0861e036eb87de4a8ba895d7475b983ebafd214e` as failed at the pytest step. Its complete traceback and passing-test count were not available in the inspected metadata. No test pass is claimed here.

This reconciliation does not mark any acceptance criterion complete merely because files or tests exist. It also does not close issue #4.

## Next dependency
Keep issue #4 open. First retrieve the complete log for the latest red Python Actions run and repair the demonstrated collection/runtime cause without weakening tests. Then continue the next unimplemented issue #4 Python slice, with focused tests, before considering React integration or release approval.

## Constraints
Synthetic data only; €0 additional spend. No mobile punches, payroll processing, live notifications, real staff/guest data, transactions, payment activation, supplier orders, external integrations, public backend, or deployment. `main` remains unchanged.
