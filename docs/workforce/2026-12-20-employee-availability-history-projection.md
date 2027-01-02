# 2026-12-20 — Employee-owned availability request history projection

**Milestone:** define the read-only self-service projection for an employee's own availability requests. This is separate from the manager review inbox and does not change submission, withdrawal, acceptance, decline, or roster publication.

## Purpose and boundary

An authenticated employee needs to see whether each availability preference/unavailability request is pending, accepted, declined, or withdrawn, and understand the interval and decision provenance. An availability request is not a shift, attendance record, or guarantee that a roster will change.

This is a Python domain/query slice only. Do not expose an HTTP route until session, CSRF/origin protection, server-derived venue membership, and route authorization are verified.

## Authorization contract

1. Require an authenticated principal with an active staff membership.
2. Resolve `venue_id` and `staff_id` from that principal on the server. The query accepts neither as caller-controlled filters.
3. Query only rows matching both resolved values. Do not perform a global staff-directory lookup.
4. Return no record-existence distinction for a request ID owned by another employee or venue.
5. Managers use the separately specified manager inbox; this self-service projection must not become a manager-wide listing.
6. Reauthorize every page/read. Opaque identifiers and cursors are not permissions.

## Minimal response projection

For each request return only:
- opaque request ID;
- kind (`preferred` or `unavailable`);
- start and end instants in UTC;
- venue timezone identifier for display conversion;
- status and current revision;
- server-recorded submission timestamp;
- decision timestamp and decision actor's venue-scoped display label, only when decided;
- withdrawal timestamp, only when withdrawn.

Do not return employee contact details, other staff identities, payroll, wage estimates, health/absence details, manager-private notes, credentials, or raw audit metadata. A decision actor label must be resolved through the same venue membership boundary; if no longer resolvable, return a neutral unavailable label.

## Ordering and pagination

Use a deterministic order of `submitted_at_utc DESC, request_id DESC`. Default page size 25; maximum 100. Reject non-integer, zero, negative, and over-limit sizes. If a cursor is introduced, it must be opaque, integrity-protected, versioned, expiry-bounded, and bound to the freshly resolved venue, staff subject, filter and sort version. A cursor replayed by another employee must fail closed.

Do not claim snapshot consistency unless the actual storage layer provides it. If only best-effort keyset pagination is available, document that concurrent withdrawal/decision may shorten later pages and require refresh. Do not use client timestamps or cursor values as authorization.

## Data semantics

- Preserve original submitted interval and status history; never infer a shift assignment from availability.
- Accepted means the manager accepted the preference request, not that a shift was created or guaranteed.
- Pending requests have no roster effect until a separate authorized roster workflow acts.
- Withdrawal is visible as a terminal state; do not erase it from employee history.
- Display UTC source timestamps and render local times using the venue timezone. Never silently reinterpret naive timestamps.
- If the underlying record is missing or corrupt, fail the page/read with a safe integrity error rather than synthesizing a status.

## Focused acceptance checks before implementation

1. Employee A sees only their own records in their active venue.
2. A colliding request ID in another venue or employee scope is not disclosed.
3. Unauthenticated and inactive-membership callers are denied.
4. Caller-supplied venue/staff filters are ignored or rejected; they cannot widen scope.
5. All four statuses are represented without changing the source record.
6. Equal submission timestamps have deterministic request-ID tie-breaking.
7. Invalid page sizes and malformed, expired, tampered, wrong-version, cross-venue and cross-employee cursors fail closed.
8. Decision actor labels are venue-scoped and degrade safely after membership removal.
9. Response contains no contact, payroll, health, credentials, manager-private notes or other employees' data.
10. Reads do not mutate requests, append audit events, acknowledge requests, create shifts, or send notifications.

## Implementation dependency and current verification

The current `backend/staff_availability.py` supplies domain submission, withdrawal and manager decision functions, but the inspected repository snapshot does not establish a durable availability-request repository or a verified authenticated Python HTTP route. The separate manager inbox and keyset pagination contracts are already documented. Implement this employee projection only after the actual persistence adapter, transaction boundary and Python test import root are verified; then add a pure venue/employee-scoped query and focused tests before any route.

No executable code or test result is claimed by this document. Synthetic identities only. No mobile punches, payroll effects, disciplinary actions, external notifications, public deployment, paid dependencies, or production data. Budget remains €0.
