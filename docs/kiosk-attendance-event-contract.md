# Kiosk attendance event contract

Status: implementation-ready domain contract; no kiosk endpoint, employee identity store, or live attendance integration is claimed by this document.

## Purpose and boundary

Specify the smallest reliable event model for recording actual attendance from an authorized venue kiosk. It is intentionally separate from roster scheduling and from employee-requested corrections. No mobile punch, GPS, camera, biometric, continuous tracking, or inferred-presence feature is included.

## Event shape

Each immutable event contains:

- `event_id`: server-generated stable identifier.
- `venue_id`: resolved from the authenticated kiosk device registration, never trusted from the request body.
- `device_id`: registered kiosk identifier.
- `staff_id`: employee selected/verified through the approved kiosk authentication flow.
- `event_type`: `clock_in`, `clock_out`, `break_start`, or `break_end`.
- `occurred_at`: server-authoritative UTC instant in RFC 3339.
- `device_observed_at`: optional device timestamp retained only as diagnostic evidence; never authoritative.
- `idempotency_key`: unique within the device and venue scope.
- `recorded_at`: server persistence timestamp.
- `source`: fixed enum `venue_kiosk`.
- `schema_version`: explicit event schema version.

Do not store biometric templates, precise location, personal-device identifiers, or unnecessary free-text notes.

## State transition rules

Maintain a per-employee, per-venue attendance state derived from the append-only event stream:

- No open work interval + `clock_in` -> open work interval.
- Open work interval + `break_start` -> open break.
- Open break + `break_end` -> work interval resumes.
- Open work interval with no open break + `clock_out` -> close work interval.
- All other transitions are rejected with a stable conflict code and do not append an event.

A break cannot be ended without a preceding break start. A shift cannot be clocked out while a break is open; require an explicit break-end event first or a separately authorized correction workflow. Do not silently synthesize missing events.

## Idempotency and concurrency

1. Enforce a database uniqueness constraint on `(venue_id, device_id, idempotency_key)`.
2. Apply each event and update its derived attendance projection in one database transaction.
3. Lock or compare-and-swap the employee's current attendance revision during state transition.
4. A replay with the same idempotency key and identical canonical payload returns the original event result.
5. Reuse of the same key with a different payload returns a conflict and creates no event.
6. Concurrent conflicting transitions must result in at most one accepted event; the loser receives a conflict response.
7. Never rely on client-side button disabling for correctness.

## Authorization and tenant isolation

- Authenticate the kiosk device and bind it to one venue server-side.
- Verify that the selected staff identity is active at that venue and permitted to use kiosk attendance.
- Do not accept caller-selected `venue_id` as authority.
- Kiosk access must not grant roster administration, HR-record access, payroll export, or manager approval.
- A manager correction is a separate, privileged, audited workflow that appends an adjustment; it never edits or deletes the original event.
- Deny unknown devices, disabled devices, inactive staff, cross-venue staff IDs, and unauthorized event types.

## Time and daylight-saving behavior

Persist authoritative instants in UTC. Render local time using the venue's configured IANA timezone. Preserve offset context for audit display. DST folds may produce two distinct UTC instants with the same wall-clock label; never deduplicate on local time text. Reject implausible device clock values for authoritative use, but retain them only if policy permits diagnostic retention.

## Minimal acceptance tests for implementation

- Valid clock-in creates one immutable event and opens attendance.
- Exact replay returns the same event without double-counting.
- Same idempotency key with changed payload conflicts.
- Two simultaneous clock-ins yield one accepted event.
- Clock-out without clock-in is rejected without persistence.
- Break-end without break-start is rejected.
- Clock-out during an open break is rejected.
- Disabled kiosk and inactive employee are denied.
- Venue A kiosk cannot clock in a Venue B employee.
- Request-supplied venue identifier cannot override the registered kiosk venue.
- Scheduled shift without a clock-in remains scheduled, not present.
- DST repeated wall-clock labels remain distinguishable by UTC instant.
- Original event remains unchanged after a manager correction.

## Operational safeguards

Use fictional staff and synthetic shifts in tests. No external notifications, payroll submission, wage deduction, automatic disciplinary decision, or public deployment. Before enabling production kiosks, implement authenticated device enrollment, staff identity verification, manager RBAC, CSRF/origin controls for browser clients, rate limiting, secret hygiene, audit retention, employee transparency and Belgian employment/GDPR review.
