# Staff break-event contract (foundation increment)

Status: design contract only; no attendance endpoint or persistence is introduced by this document.

## Scope

Represent an employee's factual break start/end events against an already-authorized, venue-scoped shift. This is not continuous monitoring and does not infer a break from inactivity, location, a roster entry, or a schedule.

## Event shape

Each append-only event carries:

- stable event ID and idempotency key;
- venue ID and staff ID resolved by the trusted server context;
- shift ID;
- event kind: `break_started` or `break_ended`;
- timezone-aware occurrence timestamp (retain the original offset and normalize for ordering);
- actor/source (for example, authenticated kiosk identity), plus recorded-at timestamp;
- optional correction reference, reason and manager approval metadata.

Do not accept a client-supplied venue as an authorization scope. A correction is a new attributable event; never rewrite or backdate the original event.

## Transition invariants

1. A break can start only for a valid shift belonging to the same staff member and venue, while that shift is in progress.
2. There may be at most one open break per staff member per shift.
3. A break end requires a matching open break on that shift.
4. Event occurrence timestamps must be timezone-aware and strictly ordered within the shift; reject impossible ordering rather than silently repairing it.
5. Duplicate idempotency keys return the original result and do not append another event.
6. A break cannot be silently closed at shift end. An unmatched start is surfaced as an exception for human review.
7. Corrections preserve original events and require an authorized manager, reason, actor and timestamp. No automatic wage deduction, penalty or disciplinary inference is permitted.

## Transaction and privacy requirements

Append the event and update the derived open-break projection in one database transaction. Enforce a unique open-break constraint (or equivalent serialized transaction) to prevent concurrent duplicate starts. Derive venue scope from the authenticated server-side principal and verify staff/shift ownership on every operation. Employees may read their own records; managers may read only their authorized venue. Expose no health diagnosis or unrelated HR data.

The source of truth is the event log; any current-break flag is a rebuildable projection. Keep retention configurable against the applicable Belgian employment, collective-agreement and GDPR requirements; do not hardcode a legal retention period here.

## Minimum focused tests before endpoint integration

- valid start/end, including timezone offsets and cross-midnight shifts;
- reject naive timestamps, start-before-shift, start-after-shift and end-before-start;
- reject second concurrent/open start and end-without-start;
- idempotent retry of each event;
- cross-venue, wrong-staff and unauthorized actor rejection;
- transaction rollback on projection failure;
- unmatched break surfaced at shift close without fabricated end;
- correction creates provenance and leaves original event unchanged.

## Dependencies / release gate

This contract does not establish that the current repository has an authenticated HTTP application, kiosk identity provider, transactional database adapter, or Belgian legal approval. Implement the domain reducer and persistence adapter with these tests before exposing any route. Keep attendance kiosk-only; no mobile punches, external notifications, payroll submission or production staff data.
