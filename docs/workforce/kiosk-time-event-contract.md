# Workforce increment: kiosk time and break event contract

**Status:** design-only increment; not an enabled endpoint or verified implementation.  
**Date:** 2026-12-27  
**Scope:** venue-scoped, kiosk-only clock and break event model.  
**Fixtures:** fictional identities and timestamps only.

## Purpose and explicit boundary

Define factual time events for a staffed venue kiosk. Do not add mobile punches, GPS, continuous presence tracking, camera-based attendance, automated lateness penalties, wage deductions or employee scoring. A scheduled shift is not evidence that a worker arrived; a punch is not proof of all working-time compliance.

## Event model

Persist append-only events with:

- `event_id`: opaque unique identifier;
- `venue_id`: derived from the authenticated kiosk's registered venue context;
- `staff_membership_id`: active venue-scoped membership;
- `shift_id`: optional link to a scheduled shift, validated within the same venue;
- `event_type`: `clock_in`, `clock_out`, `break_start`, `break_end`;
- `occurred_at`: server-recorded UTC instant;
- `venue_timezone`: IANA timezone snapshot used for local display;
- `recorded_by`: authenticated kiosk operator/device principal, not a client-supplied employee identity;
- `idempotency_key`: unique within venue and kiosk principal;
- `source`: fixed enum `venue_kiosk`;
- `correction_of`: optional reference to an earlier event;
- `reason_code`: required for manager correction; constrained enum only.

Keep original events immutable. Corrections append a new event referencing the original, record the correcting manager and timestamp, and preserve both values in audit history. Never backdate a raw event or silently overwrite a timestamp.

## State projection (derived, never authoritative)

Project each staff membership's sequence into one of `off_shift`, `working`, `on_break`, or `needs_review`. A valid basic sequence is:

- `off_shift -> clock_in -> working`
- `working -> break_start -> on_break`
- `on_break -> break_end -> working`
- `working -> clock_out -> off_shift`

Repeated clock-in, break-start without working, break-end without an open break, and clock-out while on break are rejected or routed to an explicit manager-reviewed correction workflow. Do not synthesize missing events. A missing clock-out remains an exception requiring human review, not an inferred end time.

## Kiosk trust and authorization

- Kiosk authentication must be device-scoped, revocable and bound server-side to one venue; no shared static secret in frontend code.
- Employee identity must be selected/verified through the approved kiosk flow. The server validates active membership and venue association before appending.
- A manager correction permission is separate from ordinary roster viewing. Staff can view only their own permitted time records; managers can view records for their authorized venue.
- All list/read/write queries include the server-resolved venue predicate. Cross-venue guessed identifiers must not disclose whether a record exists.
- Rate-limit kiosk event creation and enforce unique idempotency keys to prevent duplicate taps/retries.
- This contract does not authorize public exposure; implement only behind verified authentication, CSRF/origin protections as applicable, venue isolation and negative tests.

## Storage and transaction rules

Use a separate append-only `staff_time_events` table with foreign keys to venue and membership. Enforce unique `(venue_id, kiosk_principal_id, idempotency_key)`. Validate event order against the current projection and append the event plus its audit metadata in one transaction. Serialize competing events for the same membership so two kiosk terminals cannot create contradictory transitions. Preserve UTC instants; render in the venue's IANA timezone. Store the device's reported time only as optional diagnostic metadata and never use it as the authoritative event timestamp.

## Minimal implementation acceptance tests

1. A scheduled but unpunched worker remains `off_shift`; schedule alone never marks presence.
2. A valid kiosk clock-in produces one event and a `working` projection.
3. Replaying the same idempotency key returns the original event without duplicate rows.
4. A different venue's kiosk cannot punch a membership from another venue.
5. Inactive, suspended or offboarded membership cannot create an event.
6. Invalid event order is rejected without a partial audit record.
7. Concurrent duplicate/conflicting events serialize; at most one valid transition is appended.
8. Manager correction appends provenance and preserves the original event unchanged.
9. Ordinary staff cannot correct another worker's event; cross-venue manager access is denied.
10. A missing clock-out or incomplete break is surfaced as `needs_review`; no automatic timestamp or penalty is generated.
11. Venue timezone display handles daylight-saving transitions while stored instants remain unambiguous UTC.
12. No mobile/GPS/camera fields or personal data beyond the minimum identity reference are required.

## Legal and operational validation

Belgian working-time requirements and sector rules are venue/contract dependent. FPS Employment's current public guidance describes an 11-consecutive-hour daily rest baseline and a break when work exceeds six hours, while noting statutory exceptions and that break duration/modalities can be set by applicable collective agreements. Do not hardcode a universal compliance verdict in this event logger. Validate the applicable joint committee (often CP 302 for hospitality, but confirm the actual employer/activity), collective agreements, work regulations, exceptions and record-retention duties with qualified Belgian counsel/payroll expertise before using production records.

Reference: [FPS Employment — Working time and rest periods](https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and).

No automated disciplinary action, fine, negative wage adjustment or payroll submission is permitted. Corrections and disputes require employee transparency, an auditable manager review and an appeal path.

## Dependencies and next step

Before implementation, recover and inspect the actual develop Python persistence, staff membership, kiosk authentication, session revocation, venue resolver, audit/event conventions and test runner. Implement a domain service plus migration and focused transaction/tenant tests first; only then add authenticated kiosk routes. Do not infer the repository's runtime framework or expose an endpoint until those files are verified.
