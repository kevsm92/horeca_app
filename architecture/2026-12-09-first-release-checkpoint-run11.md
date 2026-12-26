# 2026-12-09 — First-release checkpoint (hourly run 11)

## Scope and inspected baseline

This is a release-readiness checkpoint, not a release approval. The remote `develop` head inspected before this increment was `0861e036eb87de4a8ba895d7475b983ebafd214e`; `main` was `46115441ddb73212178a6d24f5e5cf832485b3e7`. The current tree contains Python domain modules and tests, a private WSGI operational-metrics adapter, and a GitHub Actions Python test workflow. The README explicitly says the operational KPI slice has no public HTTP endpoint and authentication/RBAC/venue resolution/live adapters remain gated.

## New evidence at the inspected head

- GitHub Actions workflow: **Python tests**, run [48367875127](https://github.com/kevsm92/horeca_app/actions/runs/48367875127), job [148531678590](https://github.com/kevsm92/horeca_app/actions/runs/48367875127/job/148531678590).
- Run head: `0861e036eb87de4a8ba895d7475b983ebafd214e`, branch `develop`.
- Run completed 2026-12-09 17:57:20 UTC with conclusion **failure**.
- Checkout, Python setup, and pytest installation succeeded; the `Run repository Python tests` step failed.
- This is a second observed failing full-suite invocation after run [48355449431](https://github.com/kevsm92/horeca_app/actions/runs/48355449431) on parent `3057e85715809c00df27739d6bc902cc98513b74`), which also failed at the pytest step.
- No passing-test count or root-cause traceback is exposed by the job metadata read. Do not infer the current failure is identical to the earlier 20 collection errors. The full log must be retrieved and inspected before making a repair.

## Verified implementation status

- Manager roster/operational-statistics work remains the active priority under issue [#4](https://github.com/kevsm92/horeca_app/issues/4); the repository tree contains roster store, revision, publish, manager-read and operational-statistics tests. Their presence is not proof of passing execution.
- Menu catalog persistence and its store tests exist in the Python tree; full authenticated React-to-Python end-to-end integration is not certified by this checkpoint.
- Tables, reservations, inventory, purchasing/receiving, task/outbox, and seating safeguards have domain modules/tests in the tree. No assertion is made that every workflow is production-ready.
- The operational metrics WSGI adapter remains private. No public backend deployment is approved.

## Release blockers

1. **Red CI:** retrieve run 48367875127's complete test log; identify and fix the current failure without weakening tests; obtain a green run on the resulting exact commit.
2. **Security gates:** verify authenticated sessions, CSRF/browser-origin defenses, route-level authorization, server-derived tenant isolation, secret hygiene, throttling and negative tests before any public API.
3. **Integration gate:** verify the actual authenticated Python HTTP contract and React menu integration end-to-end; keep tables API integration deferred until menu integration is proven.
4. **Product and evidence gaps:** complete the issue #4 roster/dashboard slices with trustworthy source timestamps and explicit unavailable states; preserve scheduled-versus-clocked-in distinction and privacy protections.
5. **Deployment/cost gate:** no hosting provider has been verified here as both genuinely free/non-metered and free of card or surprise-billing risk. Do not deploy or create accounts.
6. **Operational safety:** payments, refunds, suppliers, email/calendar/POS/accounting integrations remain simulated or offline. Synthetic records only.

## Next dependencies

- First action: obtain the full log for run 48367875127 and compare the actual failing collection/runtime trace to the earlier diagnosis; then make one minimal corrective change and add/retain a focused regression.
- Continue issue #4's next uncompleted Python backend slice after checking its latest commits and tests; do not duplicate roster increments already present.
- Carry displaced workforce foundations, Belgian labour/GDPR review, versioned SOP/HACCP/HVAC evidence and opened-perishable label inspection work forward explicitly into their scheduled phases. None is waived by this checkpoint.

## Verification and boundaries

This document records read-only GitHub inspection and Actions metadata only. No local test command was run in this execution. The only test outcome claimed is the observed CI failure above. No production data, real transactions, supplier orders, customer/staff communications, paid services, account changes, deployments or secrets were used. `main` must remain unchanged pending green tests, security verification and review.
