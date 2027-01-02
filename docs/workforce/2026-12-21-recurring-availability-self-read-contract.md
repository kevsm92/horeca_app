# Recurring availability self-service read contract

Date: 2026-12-21
Status: implementation contract; not an HTTP endpoint
Scope: one read-only workforce increment, complementary to recurring-preference creation and withdrawal. No staff data beyond synthetic fixtures.

## Purpose

Allow an authenticated employee to inspect the currently effective recurring weekly availability preferences they own, including withdrawn history where policy permits. This is a preference record, not a shift, attendance event, leave request, or guarantee that a manager will schedule the employee.

## Proposed versioned response

`GET /api/v1/staff/me/recurring-availability`

The route must derive the employee and venue exclusively from the authenticated server-side principal. It accepts no employee ID or venue ID query parameter. Response envelope:

- `schema_version`: literal `1`
- `items[]`: opaque preference ID, weekday (ISO 1–7), local start/end time, IANA venue timezone, effective-from date, optional effective-until date, lifecycle state (`ACTIVE` or `WITHDRAWN`), positive revision, and last-updated UTC timestamp.
- `as_of`: server-generated UTC timestamp.
- `venue_timezone`: the authorized venue's configured IANA timezone.

Do not return actor names, private manager notes, other employees' preferences, or HR/absence information. A preference must not expose credentials or contact details.

## Deterministic semantics

1. A preference is effective for a date only when that date falls within its effective interval and its state is ACTIVE.
2. Withdrawn records remain historical and are never silently deleted by this read.
3. Sort by weekday, local start, then stable opaque ID; history sorts by effective-from descending and revision descending within a preference lineage.
4. Times are local wall-clock times interpreted in the declared IANA zone. They are not converted into UTC instants because a weekly preference recurs across daylight-saving transitions.
5. Reject malformed or missing venue timezone configuration rather than silently defaulting to server-local time.
6. Empty authorized result is an explicit empty list, not an unavailable response. Storage failure is unavailable and must not be reported as empty.

## Authorization and privacy

- Require authenticated ACTIVE staff membership and the `staff.availability.read_self` capability.
- Resolve employee and venue server-side; reject ambiguous membership context.
- Apply owner filtering in the storage query, not after loading a cross-venue collection.
- Do not provide a manager-wide list through this employee route. A future manager projection requires its own capability and audit policy.
- Return only the minimum fields needed for self-service. No absence reason, diagnosis, pay rate, or inferred availability score.
- This contract does not create mobile punch functionality; HORECA Time remains kiosk-only.

## Focused acceptance cases

1. Employee sees only their own active preferences in their authorized venue.
2. A withdrawn preference is absent from the active view and may appear in a separately authorized history view with state WITHDRAWN.
3. Cross-venue, suspended-membership, unauthenticated, and missing-capability requests fail closed.
4. Supplying another employee or venue identifier cannot widen the result; unknown query parameters are rejected or ignored without changing scope.
5. Empty result is distinct from repository/storage failure.
6. DST boundary weeks preserve local wall-clock values and the venue IANA timezone.
7. Ordering is stable across repeated reads.
8. Response contains no contact, credential, health, payroll, or manager-private fields.

## Dependencies and release gate

The current recurring-availability withdrawal change is proposed separately in PR #12 and is not assumed merged. Align field names and lifecycle semantics with the verified implementation before coding this read model. Implement only after the underlying preference persistence and authenticated principal are present. Add unit/contract tests plus database-level venue/owner filtering tests. Do not expose a public route until session authentication, CSRF/origin protection for browser mutations, server-derived venue context, RBAC and negative tests are verified.

No external communications, real staff records, paid services, public deployment, or additional spend are authorized by this increment.
