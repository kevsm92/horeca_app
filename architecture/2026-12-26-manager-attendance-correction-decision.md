# 2026-12-26 — Manager attendance-correction decision

## Scope
Adds a pure-Python manager/owner decision transition for an employee-proposed correction to one kiosk attendance event. This is the review counterpart to the employee submission proposal; it does not edit the original punch.

## Decision contract
- Requires authenticated manager/owner, server-trusted venue and actor identities.
- Rejects cross-venue requests, source-event/request employee mismatches, and a manager attempting to approve their own attendance record.
- Accepts only `approved` or `rejected`, only from `pending_review`, and only at the expected positive revision.
- Requires a timezone-aware server decision timestamp and a timezone-aware proposed event time.
- Returns a minimal revised request and append-only decision event. Approval additionally returns a separate adjustment linked to the immutable source event; rejection returns no adjustment.
- Uses an allowlisted output; restricted notes and source device metadata are not copied.
- No payroll, wage, roster, notification or disciplinary side effects.

## Persistence and exposure gates
The caller must atomically persist request revision, append-only event and (for approval) separate adjustment in one transaction; enforce one active request per source event; and expose only behind verified session, CSRF/origin, RBAC and tenant-isolation controls. A persisted adjustment must remain separately attributable and must not overwrite the source punch. This module is a domain function, not an HTTP endpoint.

## Verification
`python -m unittest -v backend.test_attendance_correction_decision` — 8 focused tests passed locally on 2026-12-26, covering approval/rejection, role/authentication, venue/source ownership, self-approval prevention, revision/status conflicts, timestamp validation, allowlisted output and source immutability.

Synthetic data only. €0 additional spend. No production staff records, payroll submission, external communications or deployment.
