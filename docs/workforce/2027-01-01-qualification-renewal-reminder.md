# Employee qualification renewal reminder

Status: domain-only, employee self-read enhancement. No HTTP route or station-eligibility authority is added.

## Behaviour

The existing own-qualification projection now returns `renewal_attention` and the applied `renewal_window_days` (default 30; bounded 0–365). The flag is true only when the recorded status is `verified`, a timezone-aware `valid_until` exists, and the expiry instant is between the supplied `as_of` instant and the inclusive renewal cutoff. Expired, not-yet-valid, unverified, suspended and revoked records do not trigger this reminder.

The reminder is informational only. It does not extend a qualification, alter its status, assert that a credential is legally required, determine station eligibility, notify a manager, or create a disciplinary consequence. The employee must use the existing controlled qualification review/correction process if the underlying record is wrong.

## Privacy and trust boundary

The existing projection still derives employee and venue scope from the trusted principal, filters foreign records, and excludes reviewer/evidence metadata. Synthetic records only. Do not expose this domain primitive as an HTTP endpoint until session binding, CSRF/origin protection and route authorization are verified.

## Focused tests

Adds inclusive cutoff, just-beyond-cutoff, expired, non-verified status, zero-day window and invalid/bool/out-of-range window tests. Existing authentication, tenant/employee filtering, redaction, timestamp, duplicate, limit and immutability tests remain.

## Operational/legal boundary

A reminder is not proof of legal sufficiency or permission to assign a worker to a station. Any qualification requirement and renewal interval must be defined and validated by the venue against the actual role, applicable Belgian rules and competent advice; no universal renewal period is encoded. This feature is not legal advice or compliance certification.
