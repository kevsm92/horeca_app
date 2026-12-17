# 2026-12-17 — exact-head Python CI gate for workforce implementation

## Scope
One focused verification milestone: establish whether the current workforce implementation head has a trustworthy green automated-test baseline before changing employee identity or self-service code.

## Observed repository state
- Repository: `kevsm92/horeca_app`
- Branch: `develop`
- Exact head inspected: `5b4645a81cb121e4ef2899076b4d322232b7fdce`
- Head commit: `docs(workforce): define safe staff lifecycle contract`
- Latest Actions run observed: [Python tests run #395](https://github.com/kevsm92/horeca_app/actions/runs/49963505198)
- Run head SHA exactly matches the inspected develop head.
- Workflow conclusion: **failure**.
- Job: `python-tests` — **failure**.
- Steps: checkout, Python setup and test-runner installation succeeded; `Run repository Python tests` failed.
- Combined commit status endpoint returned no status entries; this is not evidence of success.

## Implementation decision
Do not make executable workforce changes in this increment. A failed exact-head suite means a new feature cannot be responsibly described as regression-tested. The previous workforce import-collision inventory already identifies duplicate top-level module basenames across `backend/`, `prototypes/`, `python/` and root. A broad `sys.path` workaround or exclusion of failing tests would mask import ambiguity rather than fix it.

## Next bounded recovery action
Retrieve the failing job's test output and record the first collection/runtime failure with its exact module and import resolution. Then:
1. reproduce using the workflow's Python version and command;
2. choose one colliding workforce/roster module pair;
3. convert that slice to explicit package-qualified imports without global path mutation;
4. run targeted collection and behavior tests, then the full workflow;
5. only after green verification resume the pending employee self-service projection and principal-binding work.

## Workforce implementation remains gated
The inspected self-service projection still emits `venue_id` and uses `position`/`station_ids`, while the approved profile v1 allowlist requires `staff_id`, `display_name`, optional `position_label`, `employment_status`, and `profile_revision` only. It also trusts caller-supplied identity/venue arguments checked against a caller-supplied principal object; no verified session-to-membership resolver was established. Do not expose it as an endpoint.

The principal-binding migration remains blocked until the authoritative authentication/session owner and actual migration ledger/schema state are verified. No production database was inspected.

## Verification and constraints
- Remote develop head and exact-head Actions run were inspected.
- Automated tests: **not passing**; the repository Python test job failed. No local test command was run in this milestone.
- No code, schema, runtime endpoint, or test behavior was changed.
- Synthetic data only; no real staff records, invitations, communications, payroll, public endpoint, deployment, paid service or external account.
- `main` remains unchanged.
- Additional spend: €0.

This is an internal engineering gate, not a release approval or legal-compliance claim.
