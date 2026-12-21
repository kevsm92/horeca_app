# 2026-12-21 — Recurring availability date applicability

## Increment
Add a pure date-level expansion helper for an already validated recurring weekly availability preference. It checks ISO weekday and inclusive effective-date bounds, suppresses inactive records, and returns only the original local wall-clock interval plus timezone and revision provenance.

## Safety boundary
The helper does not create shifts, infer attendance or guarantee availability. It deliberately does not convert wall-clock times into UTC instants: DST gaps/folds remain unresolved pending an explicit policy in the roster-preview layer. It does not read or write storage, authorize a manager, send notifications or mutate a roster. Caller must supply a venue-authorized template.

## Verification
`python -m unittest -v backend.test_staff_recurring_availability_date` — 4 tests passed locally. Tests cover inclusive bounds, weekday mismatch, inactive status, timezone/provenance preservation, DST deferral, malformed templates and rejection of datetime instead of calendar date. No external dependencies or data.
