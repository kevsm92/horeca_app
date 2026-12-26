# Workforce punch event contract v1 (design-only)

Status: proposed, not an enabled attendance system. Synthetic examples only.
Scope: one bounded workforce-foundation increment — define an auditable, timezone-aware kiosk punch event. This does not implement a public endpoint, authentication, kiosk hardware, payroll, or employee self-service.

## Event envelope

A persisted punch is an immutable fact with these required fields:

- `event_id`: server-generated UUID.
- `venue_id`: resolved by the authenticated server-side kiosk session; never accepted from an untrusted request body.
- `worker_id`: venue-scoped fictional/test identity in development.
- `event_type`: one of `clock_in`, `clock_out`, `break_start`, `break_end`.
- `occurred_at`: RFC 3339 timestamp including UTC offset, captured by the trusted kiosk.
- `recorded_at`: server timestamp in UTC; distinct from occurrence time.
- `venue_timezone`: IANA timezone identifier (for example `Europe/Brussels`) resolved from venue configuration.
- `utc_offset_at_occurrence`: offset observed at the kiosk, retained to explain daylight-saving transitions.
- `source`: fixed enum `venue_kiosk`; no personal-phone punch channel.
- `kiosk_id`: registered venue-scoped kiosk identifier.
- `idempotency_key`: unique within venue and kiosk to make retry safe.
- `shift_id`: optional reference to a scheduled shift; never infer a punch from a schedule.
- `supersedes_event_id`: absent on original facts; correction workflows append a separately authorized event referencing the original.

## State and validation rules

1. Store the normalized instant in UTC and preserve the original offset, IANA venue zone, and original timestamp string. Do not reconstruct historical local time using the venue's current offset.
2. Enforce uniqueness of `(venue_id, kiosk_id, idempotency_key)`; a retry returns the original result and must not create a second punch.
3. Derive attendance from accepted punch events, not scheduled shifts. A scheduled worker without a clock-in remains scheduled, not present.
4. Validate the worker and kiosk against the server-resolved venue. Reject cross-venue references without disclosing whether the foreign identifier exists.
5. Apply a per-worker event state machine: clock-in only from off-duty; break-start only while clocked in and not already on break; break-end only during a break; clock-out only while clocked in and not on break. Invalid transitions are rejected, not silently repaired.
6. Treat duplicate event types as invalid unless the same idempotency key identifies the original retry.
7. Corrections never update or delete the original event. A manager-authorized correction is a new, linked record with reason, actor, server timestamp, and review status. Keep the original visible in audit history.
8. No backdating through ordinary kiosk input. Any exceptional correction is a separately reviewed record and must preserve both asserted occurrence time and actual recording time.
9. Do not derive lateness, absence, pay, deductions, discipline, or productivity scores from this contract. Such downstream use requires separate legal, sectoral, privacy, and human-review design.
10. Keep retention configurable and venue-policy-driven; restrict raw events to authorized roles and provide workers a correction/appeal path before any downstream approved timesheet use.

## Synthetic example

```json
{
  "event_id": "00000000-0000-4000-8000-000000000101",
  "venue_id": "venue-demo-01",
  "worker_id": "worker-demo-02",
  "event_type": "clock_in",
  "occurred_at": "2026-12-26T09:02:14+01:00",
  "recorded_at": "2026-12-26T08:02:15Z",
  "venue_timezone": "Europe/Brussels",
  "utc_offset_at_occurrence": "+01:00",
  "source": "venue_kiosk",
  "kiosk_id": "kiosk-demo-01",
  "idempotency_key": "demo-kiosk-01-000042",
  "shift_id": "shift-demo-2026-12-26-02"
}
```

## Minimum contract test cases before implementation

- Accept a valid event with an explicit offset and preserve UTC instant plus original offset.
- Accept both offsets in a daylight-saving fall-back hour as distinct instants.
- Reject timestamps without an offset, invalid IANA venue timezone, unknown event type, and unknown kiosk.
- Reject venue mismatch for worker, kiosk, and shift.
- Replay the same idempotency key and assert exactly one persisted event.
- Reject invalid transitions (break-end without break-start, double clock-in, clock-out during break).
- Assert corrections append a linked event and never mutate the original.
- Assert a scheduled shift without a clock-in is not counted as present.

## Dependencies / release gates

Implementation requires an inspected Python persistence/runtime layer, authenticated kiosk session, server-derived venue context, role authorization, transactional uniqueness, audit storage, and focused tests. None of those implementation surfaces were present in the inspected `develop` file set for this run. Keep this contract offline/design-only until those prerequisites are verified. No public API or deployment is authorized by this document.

## Legal/configuration caution

This is a technical event contract, not a statement of Belgian employment-law compliance. Working-time rules and sectoral derogations depend on the applicable joint committee, work regulations, worker category, and arrangement. Verify current official rules and obtain qualified review before enabling alerts, payroll exports, or other employment decisions.
