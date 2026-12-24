# Staff break-event contract (design increment)

Status: design-only contract; no API or database implementation is asserted by this document.
Scope: one bounded workforce-foundation increment — recording break start/end facts for synthetic staff records.

## Invariants

1. A break belongs to one venue-scoped staff shift. The shift and staff member must resolve inside the authenticated manager's or staff member's server-derived venue context; a client-supplied venue identifier is never an authority.
2. A break is an append-only pair of factual events: `break_started` and `break_ended`. Each event records a stable event ID, shift ID, actor ID, event kind, UTC instant, IANA venue timezone, source (approved kiosk or authorized manager correction), and server-recorded creation instant.
3. At most one break may be open for a shift. An end requires a matching open start. Duplicate event IDs are idempotent; a second distinct start while open and an end without an open start are rejected transactionally.
4. Event instants are timezone-aware. Persist UTC instants and the IANA timezone used for display; never persist ambiguous local wall-clock timestamps as the sole time value. Cross-midnight shifts remain attached to their original shift.
5. Corrections never rewrite or delete original events. A correction is a separately attributed manager action with reason, prior event reference, replacement instant, approval/provenance and audit timestamp. Corrections require authorization and optimistic revision checking.
6. Staff may read only their own shift/break records. Managers may read records for their authorized venue. HR-only absence details are outside this contract.
7. Break events describe work-related facts only. No continuous location tracking, personal-device punch flow, inferred productivity score, automatic penalty, wage deduction or disciplinary action is permitted.
8. No health diagnosis or reason is collected. Absence status/date data, if later added, must be separately permissioned and minimized.

## Suggested persistence shape

- `staff_break_events(event_id PRIMARY KEY, venue_id, shift_id, staff_id, kind, occurred_at_utc, venue_timezone, source, actor_id, recorded_at_utc, correction_of_event_id NULL, correction_reason NULL, revision)`
- Foreign keys must bind `venue_id`, `shift_id` and `staff_id` consistently. Enforce the one-open-break invariant within a transaction (for SQLite, serialize the write transaction and check for an unmatched start before insert).
- Keep the event log append-only at the application authorization boundary. Any correction is another event, not an UPDATE/DELETE.

## Command semantics

- `start_break(shift_id, event_id, occurred_at, timezone)`: authenticate; derive venue; authorize staff self-service only through the approved kiosk boundary or manager action; validate shift ownership and active shift state; normalize the instant; transactionally reject an already-open break; insert event.
- `end_break(shift_id, event_id, occurred_at, timezone)`: same trust checks; transactionally require exactly one unmatched start; reject negative/zero duration and duplicate end; insert event.
- `correct_break_event(event_id, expected_revision, replacement_instant, reason)`: manager-only within venue; preserve original event; append correction with actor and reason; reject stale revision.

## Minimum focused tests before implementation is exposed

- start then end produces one complete interval across a daylight-saving transition and a cross-midnight shift;
- duplicate event ID is idempotent and does not create a second event;
- concurrent distinct starts cannot create two open breaks;
- end-without-start, duplicate end, invalid timezone and non-positive duration are rejected;
- staff A cannot read or correct staff B's records;
- venue A manager cannot read or correct venue B's records, including with forged IDs;
- stale correction revision is rejected and original provenance remains readable;
- no route accepts mobile-punch source or client-selected venue authority.

## Dependencies / release gates

This is not an implemented endpoint, legal determination, payroll record or production attendance system. Before implementation: inspect and recover the actual Python source tree; reuse its established SQLite transaction and authentication patterns; verify the approved kiosk-only attendance boundary and role grants; add migration and focused tests; verify venue isolation and audit retention. Belgian working-time and sector CBA requirements, work regulations, GDPR lawful basis/transparency and retention must be reviewed before operational use. All fixtures must remain fictional until separately approved.
