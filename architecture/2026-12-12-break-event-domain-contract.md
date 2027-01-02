# 2026-12-12 — Break-event domain boundary (workforce foundations)

## Milestone
Define the next implementable, non-surveillance break-tracking slice without conflating a rostered break with a break actually taken.

## Domain contract
A break event is a factual, append-only event tied to a venue, staff membership, shift, actor and server-recorded UTC instant. Event kinds are `break_started` and `break_ended`. The client may supply an idempotency key and shift reference, but never the actor, venue, or authoritative timestamp. Those values come from the authenticated kiosk session and server clock.

A break interval is derived from one start followed by one end for the same staff member and shift. Do not infer a break from a scheduled roster interval. Do not silently auto-close an open break at shift end. A missing end is explicitly `open_or_unresolved` and requires an authorized correction/review workflow.

## Invariants for implementation
- Require authenticated kiosk principal, active membership, matching server-resolved venue and permission to record attendance for that staff member.
- Require the shift to belong to the same venue and staff member; reject inactive/offboarded membership.
- At most one open break per staff member/shift; enforce in the persistence transaction (SQLite partial unique index or equivalent), not only in application pre-checks.
- Reject an end without an open start, duplicate idempotency keys, cross-shift closure, and timestamps that are naive or not strictly later than the start.
- Persist immutable event provenance: event ID, venue ID, staff ID, shift ID, actor ID, event kind, server UTC timestamp, supplied idempotency key and request ID. Corrections append a separate proposed/corrected/reviewed record; never rewrite original punches.
- Employee self-service exposes only the employee's own break events and derived intervals. Manager correction requires explicit capability, reason category, expected revision and audit event; employee can view and dispute their own records.
- Store no diagnosis or inferred health information. No automated penalties, wage deductions, productivity scoring or disciplinary action.
- This is a domain contract only: no HTTP endpoint, mobile punch flow, notification, payroll output or live kiosk integration is authorized by this milestone.

## Minimal test matrix before implementation can be accepted
1. start then end produces one interval with exact elapsed duration;
2. duplicate start is rejected under concurrent requests by the database constraint;
3. end without start is rejected;
4. duplicate idempotency key does not create a second event;
5. foreign venue, foreign staff, wrong shift and inactive membership are denied;
6. end at or before start is rejected using timezone-aware absolute instants (including DST fall-back);
7. open break remains unresolved rather than being auto-closed;
8. employee projection excludes other employees/venues and includes only allowlisted break fields;
9. correction appends provenance and preserves the original event unchanged.

## Current verification and dependency
The latest inspected `develop` head is `6fc4bfe5a50cbe346c56cf2f7cc147e752d86220`. Its 2026-12-12 CI snapshot records the Python pytest job failing during collection; the collection-repair gate is not satisfied. Therefore this contract is not represented as implemented or tested, and no new executable code is being committed until focused tests can be run in the repository's Python 3.12 environment without excluding tests.

## Next dependency
Repair and verify pytest collection first; then implement the SQLite append-only break event schema and transactional start/end service as one separately tested increment. Preserve the kiosk-only attendance boundary.
