# 2026-12-25 19:00 — Minimal staff absence-status domain boundary

## Increment

Define the smallest safe absence record for roster coverage and employee self-service. This is a domain contract only; no absence table, HTTP route, payroll calculation, notifications or UI is introduced in this increment.

## Record contract

A venue-scoped absence record contains:

- opaque `absence_id`, server-derived `venue_id` and `staff_id`;
- `start_date` and `end_date` as inclusive ISO-8601 calendar dates in the venue's employment-calendar context;
- controlled `status`: `reported`, `pending_review`, `approved`, `rejected`, `withdrawn`;
- a coarse `category` allowlist: `sick_leave`, `other_authorized_leave`, `unpaid_leave`, `unknown`;
- `created_at_utc`, `updated_at_utc`, actor provenance and a monotonically increasing record revision;
- optional manager decision timestamp and a short non-medical administrative note.

The record MUST NOT contain diagnosis, symptoms, treatment, medical certificate content, free-text health narratives or inferred health status. A category may itself be sensitive; restrict it to authorized HR/manager roles and expose only the minimum roster availability projection to ordinary operational users.

## State and validation rules

1. Require authenticated, active venue membership; derive venue and staff identities from the trusted principal, never request payload fields.
2. Require real calendar dates, `start_date <= end_date`, and reject malformed dates rather than normalizing them silently.
3. New employee-submitted records begin as `reported` or `pending_review`; only an authorized reviewer may transition to `approved` or `rejected`.
4. The employee may withdraw only their own unreviewed request. A reviewed record is corrected through a new revision with actor, reason and audit provenance, never silently overwritten.
5. Reject stale expected revisions on manager decisions; duplicate submissions must be idempotent on a caller-supplied request key scoped to venue and employee.
6. Do not equate absence with a disciplinary event, lateness, a payroll deduction or proof of incapacity. No automatic penalty, wage adjustment, roster publication or external communication follows a status transition.
7. For roster visibility, return only `unavailable` plus the date interval unless the viewer has explicit HR permission. Do not reveal category or notes to peers.
8. Preserve historical status transitions append-only. Retention and access must be configured against the actual legal basis and purpose before production use.

## Focused acceptance tests required before implementation is enabled

- Reject unauthenticated callers and client-selected venue/staff identities.
- Employee A cannot read, submit for, withdraw or amend employee B's record, including across venues.
- Invalid dates, reversed intervals, unknown categories/statuses and stale revisions fail closed.
- Only a manager with the venue's HR review grant can approve/reject; employee withdrawal is limited to pending requests.
- Repeated idempotency key returns the original request without duplicate records.
- Employee self-read and operational roster projection omit diagnosis, category, notes and reviewer identity unless the exact role grants access.
- Every decision/correction records actor, UTC timestamp, prior/new revision and reason; no history row is updated or deleted.
- Rejection and withdrawal never mutate a shift punch, attendance ledger, payroll or wage.

## Legal and privacy gate

Belgian sick-leave and employment data require a separate legal-basis, purpose, access and retention assessment. This contract intentionally stores absence dates/status only and does not determine whether an employer may request or retain supporting documents. Confirm the venue's applicable joint committee, work regulations, collective agreements and current Belgian/EU data-protection requirements with qualified counsel/DPO before implementation or operational use. The 2026-12-25 workforce-rule provenance note remains the source-selection prerequisite for employment-rule calculations; this feature performs none.

## Verification status and dependencies

Architecture contract reviewed against the current develop branch's employee self-read patterns for availability and break-correction requests. No executable code or tests were changed or run in this increment. Implementation depends on an authenticated Python service boundary, HR-specific RBAC grants, immutable audit storage, and a reviewed Belgian sick-leave/privacy policy. Synthetic data only; €0 spend; no payroll, real staff data, notifications, external integrations or deployment.
