# Workforce foundation: shift event time model

Status: design increment only; no application source tree or executable test harness was reachable through the available repository operations during this run.

## Scope

Define the canonical event contract for scheduled shifts and actual attendance before implementing punch and break endpoints. This is not a payroll calculation and does not infer presence from a roster.

## Invariants

1. A scheduled shift is a plan. It never creates an attendance event and never implies that a worker is present.
2. Attendance is derived only from explicit, authenticated kiosk events: `CLOCK_IN` and `CLOCK_OUT`.
3. Breaks are explicit `BREAK_START` and `BREAK_END` events. A break is not inferred from inactivity or schedule gaps.
4. Events are append-only. A correction is a separate manager-approved record referencing the original event; it never overwrites or backdates the original.
5. Every record is scoped to a venue and worker. The venue is resolved by the authenticated server-side principal, not accepted from a client-supplied venue identifier.
6. Store the UTC instant and the IANA venue timezone used for display. Do not store a naive local timestamp as the event's sole time value.
7. Reject impossible transitions (duplicate clock-in, clock-out without an open shift, nested break, break end without break start) atomically.
8. Do not collect diagnosis or camera-derived attendance data. Absence details remain a separately authorized, minimal workflow.

## Proposed event envelope

```json
{
  "event_id": "synthetic-uuid",
  "venue_id": "server-derived",
  "worker_id": "venue-scoped-worker-id",
  "shift_id": "scheduled-shift-id",
  "kind": "CLOCK_IN",
  "occurred_at": "2026-12-11T08:03:12Z",
  "venue_timezone": "Europe/Brussels",
  "recorded_at": "2026-12-11T08:03:13Z",
  "source": "VENUE_KIOSK",
  "idempotency_key": "opaque-client-generated-key",
  "supersedes_event_id": null
}
```

All identifiers and timestamps above are illustrative synthetic values. The client may supply the event instant only under a documented kiosk clock policy; the server's `recorded_at` is authoritative for receipt and audit ordering. A future implementation should additionally record clock-health status and flag skew for human review rather than silently normalizing it.

## State transition table

| Current state | Event | Next state | Result |
|---|---|---|---|
| OFF_SHIFT | CLOCK_IN | WORKING | accept |
| WORKING | BREAK_START | ON_BREAK | accept |
| ON_BREAK | BREAK_END | WORKING | accept |
| WORKING | CLOCK_OUT | OFF_SHIFT | accept |
| OFF_SHIFT | CLOCK_OUT | — | reject |
| WORKING | CLOCK_IN | — | reject |
| ON_BREAK | BREAK_START | — | reject |
| OFF_SHIFT | BREAK_START | — | reject |
| ON_BREAK | CLOCK_OUT | — | require explicit break end first |

Apply transitions under a transaction/row lock (or equivalent compare-and-swap revision) so concurrent kiosk requests cannot both succeed. Enforce a unique constraint on `(venue_id, idempotency_key)`; a retry with the same key returns the original outcome and must not append a second event. A different key attempting the same invalid transition is rejected.

## Read-model semantics

- `scheduled`: derived from the published roster for the requested instant.
- `present`: an open attendance interval exists from an accepted `CLOCK_IN` with no later accepted `CLOCK_OUT`.
- `on_break`: the latest accepted transition is `BREAK_START` without a later `BREAK_END`.
- `upcoming`: scheduled start is in the future; it is not present.
- `unknown`: attendance events are unavailable or the event stream is inconsistent. Never coerce unknown to absent or present.

Manager views must distinguish scheduled, present, on-break, and unknown. Employee self-service may expose only the worker's own records. Manager access requires a venue-scoped workforce permission.

## Focused acceptance cases for implementation

1. A scheduled worker without a clock-in remains scheduled, not present.
2. A valid kiosk clock-in changes the read model to present.
3. Replaying the same idempotency key creates exactly one event.
4. Two concurrent clock-ins for one open shift yield at most one accepted transition.
5. A worker from venue A cannot be read or mutated under venue B's principal.
6. A manager correction appends an approval record and preserves the original event and timestamps.
7. A timezone/DST boundary round-trips the UTC instant without changing event ordering.
8. A failed or unavailable attendance source produces `unknown`, never fabricated live status.

## Not implemented or verified

No Python endpoint, database migration, authentication integration, kiosk UI, executable tests, or production connection is claimed by this document. The next code increment requires the actual `develop` source tree, verified framework/storage modules, and existing workforce/roster implementation to be fetched and inspected. Keep the API offline until session authentication, venue derivation, RBAC, CSRF/origin protection, and focused concurrency/tenant tests pass.
