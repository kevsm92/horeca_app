# Workforce availability requests — domain/API contract (design only)

**Status:** proposed contract; not implemented or executable in this repository snapshot.  
**Date:** 2026-12-17  
**Scope:** one workforce-foundation increment: employee-submitted recurring or date-bounded availability constraints for manager roster planning.

## Boundaries

- Synthetic identities only until authenticated staff access, venue RBAC, privacy review and retention controls are verified.
- A request expresses a preference or constraint; it is not a shift, attendance record, leave approval, or guarantee that a roster can satisfy it.
- No medical/diagnostic fields, reason text, automated penalties, employee scoring, or inferred availability.
- No notification delivery. Any future communication adapter remains simulated until separately authorized.
- All timestamps are ISO-8601 with offset; date-only constraints are venue-local dates with an explicit IANA venue timezone.

## Proposed records

`availability_request`:
- `id`: opaque stable identifier
- `venue_id`: server-derived tenant key, never accepted from an employee request body
- `staff_id`: authenticated principal's staff mapping
- `kind`: `unavailable` | `preferred`
- `starts_at`, `ends_at`: offset-aware instants; require start < end
- `recurrence`: optional bounded weekday/date rule; no unbounded RRULE in the first version
- `status`: `pending` | `approved` | `declined` | `withdrawn`
- `created_at`, `updated_at`: server timestamps
- `revision`: monotonically increasing integer for optimistic concurrency

Append-only `availability_request_event` records actor, event time, prior/new status, request revision and a minimal non-sensitive manager note code. Corrections append a superseding event; they do not rewrite history.

## Proposed endpoints (not live)

- `POST /api/v1/me/availability-requests`: authenticated staff; server derives venue and staff identity. Validate interval, recurrence bounds and overlap policy.
- `GET /api/v1/me/availability-requests?from=...&to=...`: staff can read only their own requests.
- `GET /api/v1/manager/availability-requests?from=...&to=...`: manager role scoped to the resolved venue.
- `PATCH /api/v1/manager/availability-requests/{id}`: manager decision requires `expected_revision`; stale revision returns 409. Manager cannot change the employee's submitted interval; request a replacement instead.
- `POST /api/v1/me/availability-requests/{id}/withdraw`: owner-only, pending requests only, revision-checked.

Responses distinguish `pending` from approved decisions. An approved unavailability request is a roster-planning input, not a payroll/absence event. A preferred time never overrides statutory rest, contractual rules, required staffing, or published roster constraints.

## Invariants and required tests before implementation

1. Tenant identity comes exclusively from authenticated server context; cross-venue IDs return non-disclosing 404/403 behavior.
2. Employees can read, withdraw and create only their own requests; manager reads/decisions require venue-scoped roster permission.
3. Invalid/zero/negative intervals and unbounded recurrence are rejected.
4. Concurrent manager decisions with the same revision: exactly one succeeds; stale writers receive 409 and no event is appended.
5. Every accepted state transition appends one immutable event in the same transaction as the state update.
6. Withdrawn/declined requests cannot silently become approved; re-submission creates a new request.
7. Requests never create clock punches, shifts, sick-leave records, wage adjustments or outbound messages.
8. Audit output excludes private data beyond identity needed for authorized venue operations.

## Dependencies / release gates

Implementation depends on verified staff identity mapping, authenticated Python HTTP application, server-derived venue context, role grants, transactional persistence and audit primitives. None of those implementation files or runnable tests were available for inspection in the source snapshot examined for this milestone. Do not expose these routes until those prerequisites and negative authorization tests exist.

## Backlog

- Implement persistence and transition service in the existing Python domain architecture after source recovery.
- Add contract, tenant-isolation, ownership, revision-race and append-only audit tests.
- Integrate requests into roster planning as advisory constraints only; preserve explicit manager review.
