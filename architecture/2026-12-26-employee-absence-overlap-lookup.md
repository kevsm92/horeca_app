# 2026-12-26 — Employee absence overlap lookup

## Delivered increment
Added a read-only Python domain projection that finds overlapping active absence requests for the authenticated employee's own venue and staff identity.

## Rules
- Inclusive calendar-date overlap; exact ISO-8601 dates only.
- Only pending-review, reported, and approved requests are considered active.
- Withdrawn and rejected requests are excluded; callers may exclude the current request while editing.
- Venue and employee identity come from the trusted principal, not request parameters.
- Output is an explicit allowlist of request ID, dates, and workflow status. Medical/health and free-text fields are not returned.
- Results are sorted deterministically. Malformed stored intervals fail closed.
- This is a warning/read projection, not an automatic rejection or disciplinary signal. It does not change request state or attendance.

## Verification
Focused test: `backend/test_staff_absence_overlap.py` (6 unittest cases authored). Local date-boundary assertions: 2 passed. Full repository test execution and CI status were not run in this environment.

## Integration boundary
The authenticated employee absence-request flow may call this projection after deriving venue/staff scope server-side. The caller must retain CSRF protection, perform durable reads under the same venue scope, and present overlaps as informational context; no HTTP route or database persistence is added here. Synthetic data only.
