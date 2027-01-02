# 2026-12-26 — Manager absence coverage projection

## Delivered increment
Added a pure Python read projection for manager/owner roster coverage. It returns only same-venue absence intervals that overlap a requested inclusive calendar window, with opaque staff/absence IDs and workflow status. It deliberately omits absence category, medical detail, attachments, administrative notes and employee narratives.

## Safety contract
- Requires authenticated manager/owner principal and server-trusted venue scope.
- Does not accept a client-selected venue; filters using principal.venue_id.
- Rejects malformed/reversed dates, windows longer than 31 calendar days, invalid statuses and malformed matching records.
- Returns no cross-venue records; sorted deterministically and bounded to 500.
- This is a domain projection only: no HTTP route, persistence, payroll effect, schedule mutation, notification or disciplinary action.
- Status can expose an absence decision to an authorized venue manager; category/health detail remains outside the operational roster projection.

## Verification
Focused unit tests cover manager RBAC, authentication, trusted venue, tenant isolation, date overlap, sensitive-field omission, invalid intervals, bounded windows/limits and deterministic ordering. Run with:
`python -m unittest backend.test_manager_absence_coverage -v`

## Legal/privacy boundary
This projection does not determine the legal basis for processing sickness or other absence information. Confirm actual venue classification, applicable Belgian employment rules, access policy and retention with qualified HR/DPO/legal review before operational use. Synthetic data only. No deployment or external communications.
