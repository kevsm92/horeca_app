# 2026-12-27 — Employee attendance-correction request self-read

## Increment
Adds a pure Python read projection so an employee can see the current status of their own attendance-correction requests, including pending review, approved, rejected, and withdrawn outcomes. This complements (but does not duplicate) the existing effective-attendance read: it exposes the request workflow, not merely the effective punch timeline.

## Contract and safeguards
- Requires authenticated principal and server-resolved venue/staff identifiers.
- Includes only rows matching that exact venue and employee.
- Exposes request ID, source event type, proposed timestamp, allowlisted reason code, status, server submission timestamp, and revision.
- Explicitly excludes manager identity/notes, device identifiers, free text, diagnosis, payroll and other HR-only fields.
- Rejects unknown states/event types/reasons, duplicate own request IDs, naive timestamps and invalid revisions.
- Uses a timezone-aware window capped at 93 days and a 1–200 result limit.
- Read-only projection; no request mutation, notification, payroll effect, or source-punch rewrite.

## Verification
Focused unit tests are added in `backend/test_employee_attendance_correction_read.py` (8 cases). The repository's Python CI is the authoritative execution environment; no local clone or Python test runner was available in this run, so test execution is **pending CI**, not claimed as passed.

## Integration boundary
A future authenticated employee route must derive principal identity from the session, query only that venue/staff scope, enforce CSRF/origin policy for browser requests, and return this allowlisted projection. Synthetic data only. No public endpoint, real staff records, communications, payroll submission, or deployment.
