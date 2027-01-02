# Effective attendance read projection — 2026-12-24 increment

Status: design contract for the next workforce read-model slice. This document does not expose an HTTP route, alter attendance facts, calculate pay, or claim legal compliance. Synthetic data only.

## Purpose

Provide one deterministic interpretation of kiosk attendance after an approved correction, while keeping original events and all review provenance visible. The current domain stores immutable `kiosk_attendance_events`, manager-reviewed `time_correction_requests`, and append-only `time_event_adjustments`; break intervals are derived separately from ordered break events. These records must not be merged destructively.

## Projection rules

1. Load only events for the server-resolved venue and staff scope. The caller must authorize the employee self-service or manager read before invoking the projection.
2. Sort source events by their recorded UTC instant and stable event ID. Never trust client-provided venue, staff, timezone, or event ordering.
3. For each source event, attach zero or one approved adjustment by `original_event_id`. A rejected or pending request has no effective-time impact. More than one effective adjustment for the same source event is an integrity error, not a last-write-wins choice.
4. Preserve both `recorded_at` and `effective_at`. The latter is the approved adjustment instant when present; otherwise it is the source event's `occurred_at`. Preserve adjustment ID, request ID, manager decision ID, reviewer identity, decision instant, and decision reason in the authorized audit view.
5. Re-sort the effective interpretation by `effective_at` only for derived interval calculations. Keep a separate source-order/audit listing so a correction cannot erase or conceal when the kiosk actually recorded the event.
6. If the effective sequence is contradictory (duplicate clock-in, break end without start, clock-out during an open break, or unresolved event ordering), return an explicit `inconsistent` state with the source records. Do not repair, infer, or silently drop events.
7. Break intervals must be paired within the same employee and authoritative shift. An open break remains open; a missing end event is not treated as a completed break. Use elapsed UTC instants across daylight-saving transitions.
8. The projection is a factual record view only. It must not infer misconduct, lateness penalties, wage deductions, payroll amounts, or legal break compliance.

## Response shape (internal domain projection)

- `source_events[]`: immutable original event ID, event type, recorded UTC instant, source, and schema version.
- `effective_events[]`: source event ID, effective UTC instant, adjustment reference if any, and correction status.
- `break_intervals[]`: shift ID, UTC start, optional UTC end, elapsed seconds when closed, and source event references.
- `integrity_status`: `consistent` or `inconsistent`; never a compliance certification.
- `generated_at`: server UTC instant; venue-local rendering is performed using the configured IANA timezone at the presentation boundary.

Employee self-service must expose only the caller's own records and an understandable correction trail. Manager access requires a separate explicit venue-scoped grant. HR health/absence details, wage rates, peer records, device secrets, and session data are excluded.

## Failure and concurrency behavior

- Missing or cross-venue source/adjustment references fail closed without revealing whether another tenant's record exists.
- A pending/rejected correction never changes effective time.
- Duplicate approved adjustments, missing referenced source events, invalid timezone configuration, or an impossible effective sequence produce an integrity error and require human review.
- Read projection never writes to the event ledger or correction tables.
- Approval remains an atomic compare-and-swap operation; this projection does not replace transaction or uniqueness constraints.

## Focused acceptance tests for the implementation

1. No adjustment: effective instant equals original event instant.
2. Pending and rejected requests: effective instant remains unchanged.
3. Approved adjustment: effective instant changes in the projection while the source event remains byte-for-byte unchanged.
4. Adjustment reference from another venue is never returned or applied.
5. Duplicate approved adjustments for one source event fail closed.
6. A correction that reorders break start/end is re-evaluated in effective UTC order and contradictory sequences are flagged, not repaired.
7. Open break remains open; no missing end is synthesized.
8. Cross-midnight and both DST transitions use elapsed UTC time and retain venue-local rendering context.
9. Employee A cannot project employee B's events; a manager without the venue grant is denied.
10. Projection is read-only and repeatable: identical ledger inputs yield identical output apart from `generated_at`.

## Dependencies / next implementation slice

- Reuse `backend/kiosk_attendance_events.py`, `backend/time_record_corrections.py`, and `backend/workforce_break_intervals.py`; do not introduce a parallel event store.
- Add a pure effective-event projection helper and focused tests first.
- Then integrate it into the existing staff self-service read boundary only after the actual session, venue-membership, staff-association, and route authorization path is verified.
- Keep the route offline/local until authenticated session, CSRF, venue isolation, authorization, secret hygiene, and relevant negative tests are proven.
- No mobile punches, real staff records, payroll export, external communication, payment activation, deployment, or additional spend.
