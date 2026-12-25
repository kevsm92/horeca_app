# 2026-12-25 — SQLite guard for availability-correction clock fields

## Scope
Add a database-level validation backstop for recurring-availability correction request windows. The domain workflow already validates strict 24-hour `HH:MM`; direct SQL writers must not be able to persist impossible clock values such as `29:00`, `09:60`, shortened strings or suffixes.

## Change
Migration `2026-12-25b_availability_correction_time_guards.sql` installs insert and update triggers on the correction-request table. It validates both clock fields' exact five-character shape, hour range 00–23 and minute range 00–59. Existing request constraints continue to own ordering and same-day-window semantics; overnight availability must use its separate explicitly modelled preference.

## Verification
Focused SQLite test: `python -m unittest -v backend.test_availability_correction_time_guards`. Tests cover valid boundary times, impossible hours/minutes, malformed shape, update bypass and unrelated-column updates.

## Boundaries
This is storage integrity only. It does not expose a route, accept client-selected venue/employee identity, mutate an employee preference, infer attendance, or contact staff. Use synthetic data only. Main remains the reviewed stable branch.
