# Staff availability — verified domain boundary and next integration gates

**Reviewed:** 2026-12-18  
**Scope:** dated employee availability requests for roster planning. This is a source review and integration contract, not a claim that an HTTP workflow is enabled.

## Verified implementation on `develop`

The current Python domain includes:

- `backend/staff_availability.py`: employee self-submission, manager accept/decline, employee withdrawal, venue/identity checks, timezone-aware interval validation, UTC normalization, revision checks, and attributed event payloads.
- `backend/staff_availability_conflicts.py`: read-only half-open interval overlap warnings scoped to matching venue and staff, excluding cancelled/voided shifts.
- `backend/roster_availability_review.py`: an offline manager-only advisory projection over supplied roster snapshots.
- `backend/test_staff_availability.py`: focused tests for submission, identity/venue denial, timestamps, manager review, self-review denial, capability checks, stale revisions, and withdrawal.
- `backend/test_staff_availability_conflicts.py`: overlap, adjacency, venue/employee filtering, cancelled shifts, and invalid timestamp tests.

These are domain functions and test modules. They do not establish that an authenticated HTTP route, durable transactional persistence, or a live staff portal is available.

## Persistence and event boundary

The domain module explicitly requires its caller to persist the returned request and event atomically and enforce idempotency on `event_id`. That is a hard integration requirement, not an optional optimization:

1. Persist request state and its audit event in one database transaction.
2. Enforce a unique constraint on event identity within the relevant venue/event namespace; a replay must return the original outcome and must not apply a second transition.
3. Enforce request revision with a conditional update (`WHERE revision = expected_revision`) so concurrent reviews cannot both succeed.
4. Commit request and event together; rollback both on any failure.
5. Keep the event history append-only. A later correction must be a new attributed event, not an edit to prior provenance.

No persistence adapter was found at the expected `backend/staff_availability_store.py` path during this review. Do not infer that no adapter exists elsewhere; locate the repository's actual storage convention before implementation.

## Domain invariants to preserve

- An employee may submit or withdraw only their own request. Venue scope is resolved from the authenticated principal.
- A manager review requires the explicit `staff.availability.review` capability, a permitted role, matching venue, and a reviewer distinct from the request owner.
- Requests are preferences, not shifts, punches, break records, absence decisions, or payroll instructions.
- Intervals are positive and timezone-aware; comparisons use UTC instants. Keep half-open interval semantics for conflict calculations.
- Conflict results are advisory and require human review. They must not auto-decline requests or penalize staff.
- Availability notes should remain optional, length-limited, and free of diagnosis or unnecessary sensitive details.

## Integration gates before any route is enabled

- Locate and reuse the actual Python HTTP/session framework and repository storage/migration conventions.
- Derive staff and venue identities from the authenticated server-side principal; never trust client-supplied identity or venue as authorization.
- Separate employee self-read/write routes from manager review/read routes and enforce the review capability server-side.
- Apply CSRF protection to cookie-authenticated writes, rate limits, audit logging, and generic error responses.
- Add database-backed transaction/replay/concurrency tests and negative cross-venue and cross-employee route tests.
- Do not expose a public endpoint or connect real employee records until those gates and privacy review pass.

## Explicit non-goals

This increment does not implement recurring availability, shift swaps, leave approval, mobile clock-in, attendance inference, notifications, employee scoring, automatic discipline, or payroll changes. It uses no real staff data and makes no employment-law compliance claim.
