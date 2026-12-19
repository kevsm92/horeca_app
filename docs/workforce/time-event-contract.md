# Workforce foundation: append-only time-event contract

**Status:** architecture increment; specification only. No HTTP endpoint or punch workflow is enabled by this document.
**Data policy:** fictional fixtures only; €0; no payroll submission, employee monitoring, or public deployment.

## Scope

Define the minimal event contract for recording a staff member's shift start/end and break start/end at a venue-controlled kiosk. A scheduled shift is not evidence of attendance. Presence is derived only from an accepted clock event, never from the roster.

## Event envelope

Each accepted event contains:

- `event_id`: server-generated immutable identifier.
- `venue_id`: resolved by the authenticated server-side kiosk session, never trusted from the request body.
- `staff_id`: venue-scoped staff identity.
- `shift_id`: shift in the same venue; validate staff assignment and allowed transition.
- `event_type`: `shift_clock_in`, `shift_clock_out`, `break_start`, or `break_end`.
- `occurred_at_utc`: server timestamp in UTC; do not accept client-supplied time as authoritative.
- `venue_timezone`: IANA timezone snapshot used for local display and legal review.
- `recorded_by_kiosk_id`: authenticated venue kiosk identity.
- `idempotency_key`: unique within kiosk + venue; duplicate submissions return the original result.
- `source`: fixed enum `venue_kiosk` for this first increment.

Do not store GPS, continuous location, biometrics, camera footage, or personal-device identifiers.

## State and invariants

1. A shift may have at most one effective open attendance interval.
2. A break may start only during an open shift and only when no break is already open.
3. A break end requires an open break; shift clock-out is rejected while a break remains open unless a separately approved correction workflow resolves it.
4. Events are append-only. A correction is a new record referencing the original event, with reason, requester, reviewer, review timestamp, and decision. Never rewrite or backdate the original.
5. Every referenced staff member, shift, kiosk, and event must belong to the server-resolved venue.
6. Concurrent duplicate requests are serialized by a database uniqueness constraint on the idempotency scope and by a transaction around transition validation + insert.
7. Invalid transitions return a stable conflict response and create no event.
8. Scheduled, clocked-in, on-break, and clocked-out are distinct statuses. A scheduled shift alone must never appear as present.

## Authorization boundary

- Kiosk credentials are device-scoped and venue-scoped; they may submit only the four event types for an assigned shift after staff identity is verified through the venue's approved kiosk flow.
- Managers may read their venue's records and submit correction requests; a distinct authorized reviewer approves corrections.
- Employees may later read only their own records and request corrections. They cannot approve their own corrections.
- No mobile punch endpoint is in scope. No anonymous or public route is permitted.

## Minimal acceptance tests required before implementation

- Cross-venue staff, shift, kiosk, and event references are rejected.
- Replayed idempotency key creates exactly one event.
- Two concurrent clock-ins cannot create two open intervals.
- Break start/end and shift clock-out transition matrix is enforced.
- Client timestamps and client venue IDs are ignored/rejected.
- A scheduled-but-not-clocked-in employee is not counted as present.
- Correction preserves the original event and requires a different authorized reviewer.
- DST boundary display uses the stored UTC instant and IANA venue timezone without changing the event instant.

## Dependencies and release gates

Implementation must wait until the repository's Python persistence and authenticated HTTP boundary are recovered and inspected. Before any route is exposed, verify session authentication, CSRF/origin defenses for browser flows, server-derived tenant isolation, RBAC, secret hygiene, rate limiting, audit provenance, and negative tests. Validate Belgian working-time and sector rules with qualified review before using records for payroll or compliance decisions.

This is an internal engineering contract, not legal advice, a timesheet approval, or proof of attendance.