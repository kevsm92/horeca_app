# Weekly roster publication contract (v1)

Status: design contract for the workforce foundation; not an implemented or exposed API.
Scope: one atomic manager publication of a venue's weekly roster. This increment does not add attendance punches, payroll, notifications, or employee self-service.

## Trust boundary
- Resolve the venue from the authenticated server-side session and authorized manager grant. Never accept a client-supplied venue ID as authority.
- Read and mutate only roster rows belonging to that resolved venue. Return a non-enumerating forbidden/not-found response for cross-venue identifiers.
- Require an authenticated manager (or more privileged venue role) for draft edits and publication. Employees may receive only their own authorized schedule through a separate read path.
- Use fictional staff and station identifiers in tests. No public endpoint is authorized by this document.

## Read and write semantics
A roster is identified by `(venue_id, week_start_date)`, where the date is the venue-local Monday. Persist the venue IANA timezone with the venue, not with each browser request.

A read returns `week_start_date`, `venue_timezone`, `revision`, `publication_status`, and shifts with stable IDs, staff IDs, optional station IDs, timezone-aware RFC 3339 start/end instants, and display-local values. Include source metadata distinguishing scheduled shifts from actual attendance events; attendance is never inferred from a shift.

Draft mutation and publication carry `expected_revision`. Compare it with the current revision inside the same database transaction as validation and write. On mismatch, make no changes and return a conflict response containing the current revision (never another venue's data). Successful mutation increments the revision exactly once.

Publication is atomic: validate the complete proposed roster, persist an immutable published snapshot and its revision, and mark that revision published in one transaction. Failure leaves the prior published snapshot untouched. Re-publishing an unchanged revision is idempotent and creates no duplicate publication event.

## Validation invariants
1. Every referenced staff member and station belongs to the resolved venue and is active/eligible for scheduling.
2. Each shift has positive elapsed duration and explicit timezone-aware start/end instants. Cross-midnight shifts end on the following local date (or later); never compare clock strings alone.
3. Reject overlapping shifts for the same staff member. Compare instants, not local wall-clock strings, so daylight-saving transitions are handled correctly.
4. Enforce maximum duration, rest intervals, working-time limits and qualification rules only when explicitly configured and legally reviewed. Do not invent universal limits or silently waive failures.
5. Multiple weekly shifts are valid when non-conflicting. Station occupancy conflicts apply only where a station is configured as exclusive for the overlapping interval.
6. Empty weeks and explicitly unassigned shifts are distinct; never fabricate assignments to satisfy coverage.
7. Schedule status never implies attendance. Actual presence requires a separately recorded, trusted kiosk punch event.

## Suggested HTTP shape (not yet implemented)
- `GET /api/v1/manager/rosters/{week_start_date}`
- `PUT /api/v1/manager/rosters/{week_start_date}/draft` with `expected_revision`
- `POST /api/v1/manager/rosters/{week_start_date}/publish` with `expected_revision` and an idempotency key

Use the repository's verified Python HTTP framework and session middleware when available; do not introduce Node/Express or create an unauthenticated route. Error classes: `401` unauthenticated, `403` unauthorized, non-enumerating `404` missing/cross-venue resource, `409` stale revision or schedule conflict, `422` structurally invalid input, and `503` unavailable persistence. Error bodies must not disclose other-venue identifiers.

## Focused acceptance tests required before implementation is exposed
- Manager in venue A reads/edits/publishes A; venue B identifiers are inaccessible even when supplied directly.
- Non-manager cannot mutate/publish; unauthenticated requests are rejected.
- Two writers read revision N; first publish succeeds at N+1, second conflicts and cannot overwrite the published snapshot.
- Validation and simulated transaction failures preserve the last published revision and snapshot.
- Duplicate publish with the same idempotency key is harmless; key reuse with a different payload is rejected.
- Same-staff overlaps are rejected, including cross-midnight and DST boundary cases; adjacent non-overlapping shifts are accepted.
- Inactive or foreign-venue staff/station references are rejected.
- Scheduled but unpunched staff remain scheduled, not clocked in; an explicit kiosk punch is the only attendance source.
- Publication triggers no email, SMS, push, payroll export, external calendar write, or employee penalty.

## Legal and privacy guardrails
Treat the roster as employee personal data. Document purpose, access roles, employee transparency, retention schedule and correction route before production use. Avoid absence diagnoses and inferred performance scores. Working-time and schedule-notice constraints must be configured only after validation for the venue's applicable Belgian joint committee, work regulations and current law. This contract is not legal advice or a compliance certification.

## Implementation dependency
The reachable repository README describes the operational KPI slice as framework-neutral and explicitly says no public HTTP endpoint is exposed; it does not identify a verified Python application path or test command. This is a design-only increment. Implementation must wait until the actual Python source tree, authentication/session middleware, database transaction layer and test runner can be inspected on `develop`.
