# 2026-12-31 — Persist manager decisions for employee break corrections

## Scope

Add a SQLite transaction for a venue manager/owner to approve or reject one pending employee break-correction proposal. This closes the persistence gap between the existing employee proposal store and the existing pure manager decision rule. It is not a new HTTP route.

## Invariants

- Venue and actor are taken from the authenticated manager principal; caller-supplied venue/actor fields are not accepted.
- The requesting employee cannot approve their own proposal.
- A request must be pending and its current revision must equal the caller's expected revision.
- \`BEGIN IMMEDIATE\` serializes competing decisions; the conditional status/revision update is checked before the append-only decision event is inserted.
- Decision rows cannot be updated or deleted. They retain venue, request, employee, shift, source attendance event, actor, action, decision time, note and revision.
- Approval records a reviewed proposal only. It does not rewrite kiosk attendance events, create a punch, calculate wages, or apply a payroll adjustment. Applying an accepted correction remains a separate authorized workflow.
- Rejection is terminal for this proposal; a replacement requires a new employee proposal and fresh review.

## Focused tests

\`PYTHONPATH=backend python -m unittest test_break_correction_decisions -v\` — 7 tests passed in the isolated local SQLite contract fixture. Coverage includes approval/rejection persistence, append-only decision provenance, manager authentication and role, self-approval denial, cross-venue isolation, stale revisions, duplicate decisions and malformed input.

The fixture reproduces the existing \`break_correction_requests\` column contract; the full repository suite and integration with the complete existing persistence module were not run in this environment.

## Remaining integration gates

- Call \`init_decision_schema\` from the backend's schema bootstrap/migration path before invoking the decision store.
- Add an authenticated manager route only after the existing HTTP/session/CSRF/RBAC gates are verified.
- Connect accepted corrections to the separate source-event correction application workflow; do not silently mutate the original attendance ledger.
- Run the full Python CI suite on the exact resulting \`develop\` head and verify tenant-isolation/concurrency at route level before any production use.
