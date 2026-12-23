# 2026-12-23 — qualification renewal reminder projection

## One bounded feature increment
Added a pure Python projection from an already authorized, venue-filtered qualification snapshot to a reminder queue. This is the first executable slice of the 19 December reminder-queue contract.

## Semantics
- Exact UTC instants determine expiry; the venue IANA timezone is used only for local display.
- Configured descending reminder offsets determine the upcoming window; no universal expiry threshold is embedded.
- Distinguishes UPCOMING, EXPIRED, UNVERIFIED, NO_EXPIRY and POLICY_UNKNOWN.
- Revoked and superseded records are omitted.
- Duplicate queue identities are idempotent only when source revisions agree; conflicting revisions fail closed.
- Read-only: no acknowledgement, verification, renewal, station eligibility, shift mutation or outbound messages.

## Security boundary
Callers must authenticate, derive venue scope server-side, authorize the employee/manager projection and filter records before invoking the function. This is not an HTTP endpoint. Evidence documents and sensitive HR data are not represented.

## Focused tests
Added pytest coverage for status distinctions, policy windows, timezone display, expiry boundary, invalid policy/timezone inputs, duplicate snapshots and omission of revoked/superseded records.

## Verification
CI is the execution authority for this repository; no local repository test execution is claimed. Synthetic data only; €0 spend; no real evidence, communications, payroll, public API or deployment.
