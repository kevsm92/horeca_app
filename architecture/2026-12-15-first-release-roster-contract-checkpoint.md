# 2026-12-15 — First-release checkpoint: roster contract boundary

## Scope
One bounded checkpoint increment: reconcile the roster-specific pytest import failure against the exact current `develop` source. This is a read-only contract review and release-gate update, not a claim that the roster feature is release-ready.

## Verified repository state
- Repository: `kevsm92/horeca_app`
- `develop` before this checkpoint: `cb0861a357b06c7c4fc47751d44ce41491a91361`
- `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7`
- PR #1 (`develop` → `main`) remains open/unmerged.
- Latest develop Actions run #292 / run ID `49380274052`: completed with failure. Setup, checkout, Python setup and pytest installation passed; test step failed.

## Exact roster contract reconciliation
Inspected `backend/roster_week.py` and `prototypes/test_roster_week.py` from the exact pre-checkpoint develop head.

The backend module exports a pure projection function:
`weekly_roster(shifts, venue_id, monday, tz_name='Europe/Brussels')`.
It validates Monday week starts and aware, positive shift intervals; filters by venue; projects cross-midnight shifts into venue-local ISO timestamps; rejects duplicate shift IDs; and explicitly labels attendance `unknown`. Its docstring expressly assigns authentication and manager authorization to the HTTP layer.

The prototype test instead imports `weekly_roster, RosterAccessError` from the unqualified module name `roster_week`, then calls a different keyword-based API (`actor`, `venue_id`, `monday`, `shifts`) and expects access-control exceptions. The actual backend module does not export `RosterAccessError` and does not implement that signature.

**Conclusion:** this is not safely fixed by adding a dummy exception or changing the backend projection into an authorization layer. The prototype test is stale/misaligned with the current domain contract. The correct remediation is to rewrite that prototype test against the actual projection signature for interval, week-boundary, duplicate-ID, venue filtering and unknown-attendance behavior; separately test manager authorization at the authenticated HTTP boundary once that route exists. Do not imply the pure projection itself provides authenticated access control.

## Release gate and next dependencies
- Pytest collection remains blocked by the repository-wide import/package collisions recorded in the 14 December exact-head CI evidence. The latest run's job metadata confirms the test step failed; no assertion pass count is claimed.
- This roster-specific mismatch is now precisely classified, but not patched or tested in this checkpoint.
- Next implementation dependency: align the prototype test with the real projection contract, then address package/test-module collection collisions without excluding tests. After collection succeeds, run focused roster tests and the complete suite.
- Before any manager roster endpoint is exposed, add authenticated manager authorization, server-derived venue scope, negative cross-venue/role tests and audit/revision controls. Scheduled shifts must never imply actual attendance.
- Menu API and all other release gates remain subject to the existing verified backlog.

## Deployment and cost decision
**NO-GO; remain offline/local.** No public backend or static publication. Authentication/session and CSRF/origin protections, route authorization, tenant-isolation evidence, secret hygiene, privacy/retention review, reproducible green CI and a genuinely free non-metered/card-free hosting route are not verified. No hosting provider/account/credential was created or activated.

No real staff/guest data, payments, supplier orders, customer communications, external integrations, subscriptions, trials or paid/metered services were used. All data remains synthetic. No changes to unrelated repositories.

## Verification limits
This increment inspected GitHub source files, branch refs, issue #4 and latest Actions metadata. No local test command was run and no source behavior was changed. Do not report the roster tests or release as passing.

**Outcome:** exact roster domain/test API mismatch documented; release remains blocked; `main` unchanged.
