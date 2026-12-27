# 2026-12-27 — Employee withdrawal of a pending attendance-correction proposal

## Increment
Adds an employee-owned withdrawal transition for an attendance correction request. This is separate from the existing request submission, employee self-read, and manager decision transitions.

## Rules
- Requires authenticated principal and server-resolved venue, employee and actor identities.
- Request must match both venue and employee; client-supplied identity is not trusted.
- Only a request in `pending_review` may be withdrawn. A stale revision fails closed.
- Withdrawal advances the request revision and emits a separate append-only audit event. It does not alter the original kiosk punch or any effective attendance adjustment.
- Exact replay using the same event ID and timestamp is idempotent. Reusing an event ID or attempting to reinterpret a completed withdrawal is rejected.
- Requires a timezone-aware server timestamp; output is normalized to UTC.
- No manager decision, payroll effect, penalty, employee notification, or mobile punch capability is introduced.

## Persistence integration
The service must atomically persist the new request state and audit event, enforce venue-scoped request/event uniqueness, and serialize withdrawal against manager review (transaction/row lock or compare-and-swap on revision). The existing manager decision path must treat `withdrawn` as terminal. The original source event remains immutable. Keep only the minimum employee-visible withdrawal metadata.

## Verification
Focused unit suite: `python -m unittest -v backend.test_attendance_correction_withdrawal` (8 tests authored). CI execution is required before this increment is considered verified.

Synthetic fixtures only. €0 additional spend; no live staff data, payroll submission, external communications, or deployment.
