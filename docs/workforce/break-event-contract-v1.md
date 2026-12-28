# Workforce foundation: break-event contract (2026-12-28)

## Scope

This increment defines the event contract for recording a worker's rest-break start and end. It is an offline/domain contract only: no HTTP route, kiosk UI, payroll export, employee monitoring, or live staff data is introduced.

## Trust boundary

- Events are written only by an authenticated, venue-authorized kiosk/operator workflow in a future implementation.
- The server derives `venue_id`, actor identity, event timestamp, and event sequence. Clients must not supply authoritative venue or actor values.
- Use fictional staff identifiers in development fixtures.
- A schedule is not evidence that a break occurred. A missing event is unknown, not proof of a missed break.
- Corrections are append-only, attributed to the correcting manager, include a reason, and preserve the original event. Never silently rewrite history or backdate an event.
- No automatic wage deduction, penalty, disciplinary inference, or employee score may be derived from this record.

## Event shape (version 1)

```json
{
  "event_id": "uuid",
  "schema_version": 1,
  "venue_id": "server-derived",
  "worker_id": "venue-scoped-fictional-id",
  "shift_id": "venue-scoped-shift-id",
  "kind": "break_started",
  "occurred_at": "2026-12-28T12:15:00+01:00",
  "recorded_at": "2026-12-28T12:15:02+01:00",
  "recorded_by": "server-derived-actor",
  "source": "authorized_kiosk",
  "sequence": 1,
  "correction_of": null,
  "reason": null
}
```

`occurred_at` must include an explicit UTC offset; `recorded_at` is server-generated and immutable. Persist normalized UTC instants while retaining the supplied offset for audit/display. Venue timezone is configured separately as an IANA timezone; never infer it from the browser.

## State and invariants

1. A worker/shift may have at most one open break.
2. `break_started` is valid only when no break is open for that worker/shift.
3. `break_ended` is valid only when a break is open; it closes the most recent unmatched start.
4. Events must belong to the same venue, worker, and shift. All referenced records are resolved within the server-derived venue.
5. Concurrent starts must be serialized transactionally; a uniqueness/locking invariant must prevent two open breaks.
6. Event IDs are idempotency keys: replaying the same ID and identical payload returns the original result; reuse with a different payload is rejected.
7. An end timestamp must be later than its matching start. Out-of-order or implausible events are rejected for manager review, not silently reordered.
8. A manager correction appends a correction record with actor, timestamp, reason, and reference to the original. It does not erase or mutate the source event.
9. An incomplete break remains open/needs review. It is not auto-closed at shift end and must not be interpreted as a legal breach automatically.

## Minimal acceptance test matrix for implementation

| Case | Expected result |
|---|---|
| Start then end in same shift | Accept; duration derived from paired instants |
| Second start before end | Reject; existing open break unchanged |
| End without start | Reject |
| Duplicate identical event ID | Idempotent replay |
| Same event ID, altered worker/kind/time | Conflict |
| Cross-venue worker or shift reference | Reject without disclosing foreign record |
| Two concurrent starts | Exactly one accepted |
| End earlier than start | Reject |
| Timestamp without offset | Reject |
| Manager correction | Append-only correction with reason and provenance |
| Shift ends with open break | Preserve as unresolved; require authorized review |
| Scheduled break but no events | Display unknown/not recorded, not completed or missed |

## Implementation dependencies

- Existing verified Python persistence and transaction layer.
- Authenticated session and server-derived venue context.
- Venue-scoped worker/shift authorization and kiosk-only attendance boundary.
- Append-only audit/event storage and concurrency-safe transaction support.

Until those dependencies are inspected and tested in the repository, this contract is not an implemented or legally validated timekeeping feature.
