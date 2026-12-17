# Kiosk punch event contract — 17 December 2026

## Scope of this increment

Define the smallest safe domain contract for recording an employee's actual attendance event from an approved venue kiosk. This is a workforce-foundation dependency, not a mobile punch feature and not a claim that attendance code already exists.

## Invariants

1. A scheduled shift is a plan. It never implies that an employee is present.
2. Presence is derived only from a persisted, accepted clock-in event that has not been superseded by a clock-out event.
3. Every punch is venue-scoped. The venue is resolved by the authenticated kiosk session on the server; a client-supplied venue identifier is never an authority.
4. A punch records the employee, event kind, server-received UTC instant, venue timezone identifier, kiosk/device identity, and immutable event identifier.
5. The client may supply an idempotency key, but not the authoritative event timestamp, employee role, venue, or approval state.
6. Replays with the same idempotency key and same canonical payload return the original result. Reuse with a different payload is rejected as a conflict.
7. Clock-in/out transitions are serialized per employee and venue. Duplicate clock-ins, clock-out without an open attendance interval, and cross-venue transitions are rejected without mutating state.
8. Corrections are separate manager-authorized records referencing the original event. Original events are never edited or deleted; correction reason, actor, time, and approval provenance are retained.
9. Employee self-service may read only that employee's own attendance records. Manager access requires an explicit venue-scoped workforce permission.
10. No GPS, continuous tracking, personal-device punch, biometric identification, automated discipline, wage deduction, or inferred productivity score is part of this contract.

## Minimal event shape

- `event_id`: server-generated stable identifier
- `venue_id`: server-resolved tenant identifier
- `employee_id`: employee selected through the authenticated kiosk workflow
- `kind`: `clock_in` or `clock_out`
- `occurred_at_utc`: server timestamp
- `venue_timezone`: IANA timezone captured for display/audit context
- `kiosk_id`: registered venue device identity
- `idempotency_key`: unique within venue and operation
- `recorded_by`: authenticated kiosk principal
- `supersedes_event_id`: nullable; reserved for explicit correction lineage, not ordinary punches

The authoritative attendance interval is a projection over the append-only events. It must not be the only retained record.

## Transaction boundary

Within one database transaction: validate kiosk principal and venue, resolve eligible employee membership, acquire the per-employee/venue transition lock, check idempotency, validate the state transition, append the event, update the attendance projection, and persist the idempotency result. Roll back all writes on any failure.

A database uniqueness constraint should prevent more than one accepted open attendance interval per employee and venue. Application-level checks alone are insufficient under concurrent kiosk requests.

## Required focused tests before implementation is exposed

- scheduled-but-not-clocked-in employee is not shown as present
- accepted clock-in changes actual-presence projection
- duplicate idempotent retry returns the original event
- conflicting idempotency-key reuse is rejected
- concurrent clock-in requests yield exactly one accepted transition
- clock-out without clock-in is rejected
- second clock-in while already clocked in is rejected
- venue A kiosk cannot punch an employee belonging only to venue B
- employee self-service cannot read another employee's records
- manager without workforce permission cannot read venue attendance
- correction preserves the original event and records approver provenance
- daylight-saving transition display remains correct using stored UTC instants and IANA timezone

## Explicitly deferred

Break start/end events, correction UI, manager approval workflow, roster integration, retention configuration, and API routes are separate increments. No HTTP endpoint should be exposed until authentication, authorization, CSRF/origin protections, session revocation, secret hygiene, and tenant-isolation tests are verified.

## Status and limitation

This is a contract/specification only. The reachable `develop` README describes a framework-neutral operational KPI slice and says it has no public HTTP endpoint; the repository source tree and runnable test harness were not available through the inspected GitHub file/search operations in this run. Therefore no implementation or tests are claimed. Use synthetic identities only. No external service, payment, communication, device, or deployment was activated.
