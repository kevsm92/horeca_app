# 2026-12-17 — Employee self-service break visibility contract

## Scope

One workforce-foundation increment: specify how factual kiosk break events become visible to the employee concerned. This is a read-model integration contract only; it does not add a punch route, alter attendance records, or infer breaks from roster data.

## Verified baseline

At develop head `259de45069e4de2fe868c6b4e1a9eeddd5f3c3b6`:
- `backend/staff_self_service_projection.py` projects only allowlisted profile, future-shift, attendance-event and availability-request fields for the authenticated employee's own venue and staff ID.
- `backend/test_staff_self_service_projection.py` covers ownership, allowlisting, timezone-aware shift ordering and authentication.
- `architecture/2026-12-12-break-event-domain-contract.md` defines append-only `break_started` / `break_ended` events, kiosk authority, idempotency, same-shift pairing and unresolved open breaks. It explicitly forbids auto-closing missing ends.
- The latest recorded exact-head CI evidence is red due to pytest collection/import-root failures. A prior 177-error inventory attributes those failures to unresolved top-level imports across multiple source roots. No local Python 3.12 environment was available in this run to establish a passing focused test result.

## Read-model contract

Extend the employee projection only after the focused collection gate is restored. Accept a server-loaded event collection; do not accept client-supplied actor, venue, staff identity or authoritative timestamps.

Allowlist exactly:
- `event_id`
- `shift_id`
- `event_type` (`break_started` or `break_ended`)
- `occurred_at` (timezone-aware ISO-8601 instant)
- `timezone` (IANA zone recorded by the trusted attendance boundary)

Filter by both the authenticated principal's venue and staff ID before projecting. Reject malformed event types, missing IDs, naive timestamps and events whose shift ownership cannot be established. Sort by absolute UTC instant, then stable event ID. Never expose kiosk/device identifiers, network addresses, manager notes, correction rationale, other staff records, pay, diagnosis or HR-only fields.

Return raw factual events, not an asserted compliance result. A derived interval may be presented only when a valid start is followed by a matching end for the same staff member and shift. An unmatched start remains `open_or_unresolved`; it is not silently closed at shift end. A correction must remain a separately attributed proposed/reviewed record and must not rewrite the original event.

## Focused acceptance tests

1. Employee sees only their own break events within the server-resolved venue.
2. Foreign-venue and other-staff events are omitted even if their timestamps are malformed (filter ownership before parsing unrelated rows).
3. Allowlist strips device, network, manager and HR-only fields.
4. Unknown event kind, missing event ID/shift ID, and naive timestamp fail closed for an owned event.
5. Events sort by UTC instant across differing offsets and DST transitions.
6. Start/end pair only within the same shift; end without start is not a completed interval.
7. Unmatched start remains unresolved; shift end does not manufacture an end.
8. Correction proposal is visible only to authorized employee/manager scopes and retains original event provenance.
9. Authentication, staff identity and venue mismatch deny the entire projection.

## Safety and integration boundary

This projection is read-only. Punch creation remains kiosk-only, with actor and venue derived from the authenticated kiosk session and time from the server clock. No mobile punch flow, employee scoring, automatic discipline, wage adjustment, diagnosis storage or payroll submission is introduced. Any later HTTP exposure remains blocked until session/CSRF, route authorization, tenant isolation, secret hygiene and relevant tests are verified.

## Outcome and next dependency

This increment defines the missing employee-facing read-model seam between the existing break-event contract and the existing own-records projection. No executable source changed and no tests are claimed as run in this increment. Next: restore deterministic pytest collection for the backend package, then implement the allowlisted break-event projection with focused tests in the same source-root convention.
