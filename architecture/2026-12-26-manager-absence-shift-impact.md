# 2026-12-26 — Manager absence-to-shift impact projection

## Delivered increment
Adds a pure Python manager/owner projection joining venue-scoped absence intervals to scheduled shifts on matching calendar dates. It returns only shift/staff/absence opaque IDs, date, workflow status and an explicit `attendance_status: not_inferred` marker.

## Safeguards
- Authenticated manager/owner and principal-derived venue are mandatory.
- Cross-venue rows are excluded; rejected/withdrawn absence states do not create coverage impacts.
- No diagnosis, category, notes, attachments, payroll data or employee narrative is returned.
- Date window is canonical ISO calendar dates, inclusive, at most 31 days; output bounded to 500.
- Domain projection only: no HTTP route, persistence, roster mutation, notification or payroll action.
- A scheduled shift is never proof of attendance or absence from work.

## Verification
Run `python -m unittest backend.test_manager_absence_shift_impact -v`. Tests cover RBAC, venue isolation, active-state filtering, sensitive-field omission, invalid intervals, limits and non-inference of attendance. Seven focused tests passed in an isolated Python execution of the exact module and test source for this increment.

## Follow-up
Before operational use, connect trusted persistence and an authenticated manager route with CSRF protection; ensure absence and roster snapshots share consistent revisions; validate access/retention with qualified Belgian HR/DPO advice. Synthetic records only. No deployment or external communications.
