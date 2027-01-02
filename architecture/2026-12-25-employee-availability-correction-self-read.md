# 2026-12-25 — Employee availability correction request self-read

## Scope

Add a read-only domain projection for an employee to review the status of their own recurring-availability correction requests. This follows the request submission and manager-decision lifecycle added on 2026-12-25; it does not duplicate that write workflow.

## Contract

- The caller supplies an authenticated principal with server-derived `venue_id` and `staff_id`.
- Query predicates constrain both venue and employee; callers cannot select another employee's records.
- Results are newest-first and bounded to 1–100 rows (default 50).
- The projection exposes request window, reason, base preference revision, pending/approved/rejected state, submission time, manager review time and review note.
- It deliberately omits venue ID, employee ID and reviewer identity.
- `approved` means the manager accepted the requested correction for follow-up; it does **not** mutate the recurring preference. A separate revision-checked preference update remains required.
- Empty history is a valid result. No HTTP route or frontend wiring is introduced in this increment.

## Verification

Focused synthetic SQLite unit tests cover authentication and trusted identity, venue/employee isolation, newest-first ordering, manager decision visibility without reviewer identity, bounded limits and empty results. The local focused command is `python -m unittest -v backend.test_employee_availability_correction_read`.

## Limits

This is a Python domain/storage projection, not a public API. The caller must enforce authenticated session and venue membership before invoking it. No real employee data, notifications, payroll actions, external services, deployment or spending.
