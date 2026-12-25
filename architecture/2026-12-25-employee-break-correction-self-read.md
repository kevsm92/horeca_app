# 2026-12-25 — Employee self-read for break correction requests

## Increment
Added a read-only projection so an employee can review their own kiosk attendance/break correction proposals and manager decision notes. This is separate from the correction proposal lifecycle and the existing general self-service shift/break event projection.

## Contract
- Requires an authenticated principal with server-derived venue and staff identities.
- Filters by both venue and employee; client input cannot select another employee.
- Returns newest-first, bounded history (1–100; default 50); empty history is valid.
- Includes proposal status, requested event time, submission/decision/withdrawal times and decision note.
- Omits reviewer identity and venue/employee identifiers from each row.
- Rejects naive timestamps and unknown statuses.
- Does not change attendance events, approve corrections, or expose an HTTP endpoint. Attendance changes remain a separate authorized manager-reviewed workflow.

## Focused verification
Run from the `backend/` directory:
`python -m unittest -v test_employee_break_correction_read`

Synthetic tests cover tenant/employee filtering, authentication and trusted identity, newest-first order, bounds, empty state, withdrawal visibility, reviewer privacy, timestamp validation and unsupported statuses.

## Limits
Domain projection only. The caller must enforce session, membership and RBAC before invoking it. No real employee data, mobile punches, payroll actions, external notifications, live integrations, deployment or spending.
