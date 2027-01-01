# Station-role eligibility policy — 2026-12-31

## Increment

Add a small, pure policy gate for a roster assignment to a venue station that has an explicit station.required_role_codes configuration. When a station lists required role codes, at least one matching role grant must be active for the staff member at the assignment evaluation time.

## Trust and privacy boundaries

- The caller must load the station, staff membership, role grants and enabled permission-set versions from trusted persistence after deriving the venue from its authenticated context.
- Station and membership venue IDs must match the trusted venue; membership must be active.
- A grant is accepted only when the existing role-grant policy considers it active, unrevoked, unexpired and on an enabled permission-set version.
- Only a minimal decision and matched role code are returned; grant identifiers and grant provenance are not exposed by this helper.
- A station with no configured role requirement remains unrestricted by this helper. It does not invent qualification requirements or infer employee skill.
- This is not a legal qualification or certification determination, and must not be used for disciplinary scoring.

## Scope limitation / next integration

This is a reusable policy increment only. It does not yet wire the guard into prepare_shift_edit, roster publication, an HTTP route, or persisted station configuration. Before any route relies on it, the roster write path must load the authoritative venue station and grants within its trusted transaction, call this gate for every affected assignment, and preserve the existing revision/concurrency and venue-isolation guards. A follow-up should integrate that gate into draft shift edits and publish readiness with focused tests.

## Verification

Focused tests cover an active matching grant, no configured requirement, missing/revoked/expired/disabled grants, grants for another staff member or venue, inactive membership, cross-venue station, invalid role policy and naive timestamps. The helper is pure and makes no external calls or changes to roster data.
