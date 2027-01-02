# 2026-12-26 — Employee withdrawal of a pending absence request

## Delivered increment

Added a pure Python domain transition allowing an authenticated employee to withdraw their own absence request while it is still pending manager review. Withdrawal is a new revision (pending_review to withdrawn), not deletion; the result includes a separately attributed event with a timezone-normalized server timestamp.

## Guardrails

- Requires trusted principal-derived venue, staff and actor identities; cross-venue and other-employee access is denied.
- Requires the current positive request revision and rejects stale revisions.
- Only pending_review can be withdrawn; approved, rejected and already-withdrawn records are immutable through this operation.
- Validates canonical ISO calendar dates and a timezone-aware timestamp.
- Uses an explicit output allowlist. Diagnosis, medical notes, attachments, reason text and other HR-only fields are not copied.
- Does not change a published roster, attendance, pay, payroll, or notify anyone.

## Verification

Focused test file: backend/test_staff_absence_withdrawal.py.
Local focused result: 6 tests passed with Python unittest (temporary isolated run). Repository-wide CI is triggered by the develop push and must be checked separately.

## Integration boundary / next dependency

This is domain-only. A caller must atomically persist the revised request and event, enforce unique event IDs and optimistic concurrency in storage, then expose it only through an authenticated employee route with server-derived identity and CSRF protection. No HTTP route or durable persistence is claimed. Synthetic data only; no external communication, payroll effect, deployment or spending.
