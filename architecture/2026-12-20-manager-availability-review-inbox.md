# 2026-12-20 — Manager availability review inbox projection

## Scope
Define one read-only workforce feature increment: a manager's venue-scoped inbox of pending employee availability requests. This is a query projection only. It does not change request decisions, roster publication, shift assignment, or employee eligibility.

## Verified source boundary
The current `backend/staff_availability.py` domain functions support employee-owned submission and withdrawal plus manager accept/decline with venue scope, explicit `staff.availability.review` capability, self-review denial, and optimistic revision checks. Submission/review return request and audit-event values; callers remain responsible for atomic persistence and idempotency. This projection must consume persisted request records only; it must not reconstruct pending state from audit events or client fixtures.

## Query contract
A future manager-only read operation accepts:
- server-resolved venue from the authenticated principal;
- bounded page size (default 25, maximum 100);
- opaque continuation cursor bound to venue, filter and sort version.

It returns pending requests only, ordered by `submitted_at_utc ASC, request_id ASC` so older unresolved requests are not hidden by newer traffic. Each row contains request ID, staff display label from the venue membership directory, requested interval in UTC plus venue-local rendering metadata, submitted timestamp, current revision and a minimal employee-provided note only if the product later explicitly approves such a field. No contact details, pay, absence/health information, manager notes or other employees' profile attributes.

The cursor is opaque and integrity-protected by the eventual service; clients cannot choose venue, employee, status or sort order. A cursor from another venue or filter must fail closed. Unknown/deleted staff membership is represented as an unavailable display label, never resolved through a global directory lookup.

## Consistency and decision hand-off
- Read is side-effect free: no acknowledgement, event, notification or mutation.
- Return the request revision unchanged; the subsequent review command must submit that revision and retain the existing compare-and-swap conflict behavior.
- A request reviewed or withdrawn after page creation may appear stale. The UI must refresh or receive a conflict on decision; the projection must not claim a lock or reserve a roster slot.
- Duplicate request IDs in persistence are an integrity error, not silently deduplicated.
- Use persisted server timestamps; do not infer submission time from interval start or client clocks.

## Authorization and privacy
Require authenticated principal, active membership in the resolved venue, manager/owner/HR-manager role and the explicit review capability. Deny self-review as already required by the command domain. Scope the storage query by venue before joining staff labels. Employees use a separate own-request view and cannot call this manager projection. No mobile punch, continuous monitoring, employee scoring, automatic discipline, payroll side effect or external communication.

## Focused acceptance tests
1. Unauthenticated, inactive-membership, wrong-venue, non-manager and missing-capability callers are denied.
2. A manager sees only pending requests in their server-resolved venue; colliding request IDs in another venue never leak.
3. Self-reviewer cannot use the inbox to decide their own request.
4. Results are stable across equal submission timestamps using request ID as tie-breaker.
5. Page size boundaries are enforced; malformed, tampered, cross-venue and stale-version cursors fail closed.
6. A second page has no duplicates or omissions under a fixed snapshot; concurrent changes are explicitly marked stale or require refresh.
7. Reviewed/withdrawn requests do not appear in a fresh pending query.
8. The projection does not mutate records, emit audit events, send notifications or reserve shifts.
9. Response schema excludes contact, payroll, HR and health fields.
10. A stale revision returned by the inbox is rejected by the existing review command.

## Implementation dependency
Before coding, inspect the actual persistence adapter and test import root. Add the venue-filtered query and projection as a pure service first, then its focused tests; only add an HTTP route after session, CSRF, venue resolution and route authorization are verified. The GitHub connector can inspect repository files but does not provide a checked-out Python runtime in this run, so no runtime test or endpoint is claimed here.

Synthetic-only; no external communication, deployment, paid service, or additional spend.
