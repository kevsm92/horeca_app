# 2026-12-19 12:00 — qualification queue implementation gate

## One bounded milestone
Reconcile the qualification-renewal queue contract with the latest exact-head CI evidence before adding executable workforce code.

## Verified repository state
- Repository: `kevsm92/horeca_app`
- Target: `develop`
- Inspected head: `a1c240867a6512de0d35de4ed143e1128e76ce47`
- Head message: `docs(workforce): define qualification renewal reminder queue`
- Latest commit parent: `edb11275fdf81b1270c55c110eed8708c12ab78f`
- `main` inspected at `46115441ddb73212178a6d24f5e5cf832485b3e7`.

## Qualification work already present
- 18 Dec: station qualification eligibility contract.
- 19 Dec: reminder queue contract, including configured reminder windows, venue-local display, explicit UPCOMING/EXPIRED/UNVERIFIED/NO_EXPIRY/POLICY_UNKNOWN states, employee acknowledgement, manager follow-up, and no outbound communication.
- The 19 Dec contract's next implementation slice is a pure projection over an already authorized, venue-filtered qualification snapshot.

## Current exact-head CI evidence
- Workflow run [#508](https://github.com/kevsm92/horeca_app/actions/runs/50473561971), head SHA matches the inspected develop head.
- Job [python-tests](https://github.com/kevsm92/horeca_app/actions/runs/50473561971/job/155739872987) completed with **failure**.
- Checkout, Python setup, test-runner installation succeeded; the repository Python test step failed.
- The available job metadata does not include stdout/stderr, collection counts, failing test names, or exit detail. Therefore this run cannot establish whether the historical pytest collection collision has changed or whether new assertion failures exist.
- The previous detailed diagnosis (18 Dec) recorded 1,273 collected / 133 collection errors / exit 2 at an earlier head. That count must not be attributed to today's head.

## Decision and next dependency
Do not add the projection runtime module yet: the repository-wide CI gate is still red and its exact current failure mode is unavailable through the inspected job metadata. Do not mask failures with broad exclusions or global import-path mutation. Retrieve the run's actual log output, classify the first concrete current-head failure, and repair the smallest import/test boundary. Then implement the pure queue projection and focused tests against the verified qualification snapshot shape.

## Safety and release status
- This milestone changes no runtime source or tests.
- No local tests were run; no passing result is claimed.
- No live staff records, evidence attachments, external reminders, payroll, public endpoint, or deployment.
- No new account, paid/metered service, transaction, or spend (€0).
- `main` remains untouched at `46115441ddb73212178a6d24f5e5cf832485b3e7`.
