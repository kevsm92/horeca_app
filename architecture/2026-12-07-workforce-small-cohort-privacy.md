# Workforce trend small-cohort suppression (2026-12-07)

## Increment
Manager analytics now has a reusable suppression rule for workforce trend buckets. Counts below a configurable minimum (default 3) are returned as `null` with status `suppressed_small_cohort`; missing source values remain `null` with status `unavailable`. Counts at or above the threshold remain available. Inputs are validated and the function does not mutate caller-owned rows.

## Scope and limits
- Apply to aggregate workforce trend/reporting views, not the live operational staffing board: managers still need accurate scheduled and explicitly clocked-in headcounts to run a shift.
- This is a small-cell disclosure control, **not** anonymisation, differential privacy, or a guarantee against inference from repeated/differenced queries.
- Do not expose individual employee rows, punch histories, absence reasons, health information or employment terms through this helper.
- A future API must enforce manager permission and server-derived venue scope before calling it; the helper itself is not an authorization boundary.
- Keep unavailable distinct from zero and document the threshold and suppression in exported reports.

## Verification
Focused unit tests cover small/large cohorts, unavailable values, invalid inputs, non-mutation and malformed rows. This policy does not alter payroll, attendance, roster or disciplinary decisions.
