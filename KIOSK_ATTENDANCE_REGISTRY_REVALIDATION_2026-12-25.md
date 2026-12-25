# Kiosk attendance registry revalidation — 2026-12-25

## Delivered increment

The attendance write command now accepts an optional trusted `principal_revalidator(db, kiosk)` guard. When supplied, it executes after `BEGIN IMMEDIATE` and before idempotency lookup, attendance-state transition, event insertion, or projection update. A false result or non-callable guard fails closed with `PermissionError`. The kiosk principal carries the authenticated registry generation so rotation invalidates a previously authenticated principal; revocation is rejected because the registry row is disabled.

The focused test extends `backend/test_kiosk_attendance_events.py` to enroll a synthetic kiosk, authenticate it, append one event with a matching registry generation, revoke it, and verify a later write is rejected without adding an event.

## Important integration contract

- Every network-facing attendance adapter MUST supply a revalidator that reads the authoritative registry using the same SQLite connection passed to the attendance command and checks device ID, venue ID, enabled state, and generation.
- The adapter must construct the principal only from `authenticate_kiosk`; request-body venue/device/generation claims are untrusted.
- The revalidation query runs under the attendance write transaction, preventing a concurrent rotation/revocation from committing between validation and append on the same SQLite database.
- Legacy direct domain callers may omit the optional callback for compatibility; that does not make them suitable for network exposure.
- The revalidator must not open another database connection or perform network calls while the write lock is held.
- The optional callback does not implement rate limiting, HTTP authentication, CSRF/origin checks, secure provisioning, or session management.

## Verification status

The patch and focused test are committed to `develop`. This automation environment has GitHub read/write access but no repository checkout or Python test runner, and no workflow-dispatch capability was exposed. Therefore the new test has **not** been executed here; no pass is claimed. Run:

```bash
python -m pytest backend/test_kiosk_attendance_events.py backend/test_kiosk_device_registry.py
```

before integrating any route. Review the test fixture/import layout and run the complete backend suite in the next validation window.

## Privacy and legal boundary

Only synthetic staff/device records are used. The module records factual attendance transitions, not continuous location or behavioural telemetry. Belgian Data Protection Authority guidance emphasizes GDPR purpose limitation, employee transparency, access controls, and appropriate retention for workplace data; actual deployment requires a venue-specific lawful-basis, notice, retention, and access review.
