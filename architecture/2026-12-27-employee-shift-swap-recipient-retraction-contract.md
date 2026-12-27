# 2026-12-27 — Shift-swap recipient acceptance withdrawal boundary

## Scope

Define one missing employee self-service transition: the named recipient may retract an accepted shift-swap offer while it is still awaiting manager review. This is separate from the existing offerer withdrawal transition. It must not be conflated with declining an offer before acceptance.

## Preconditions

- Caller is authenticated and server-resolved to the offer's venue and the exact `recipient_staff_id`.
- Offer status is exactly `pending_manager`, meaning the recipient accepted and manager review has not yet occurred.
- The supplied expected roster revision is an integer (not bool) equal to the offer's captured publication revision.
- Retraction timestamp is timezone-aware and not earlier than the recorded recipient acceptance timestamp.
- The acceptance timestamp and recipient actor provenance must exist and be valid; missing provenance is a hard failure, not a reason to infer a timestamp.

## Resulting transition

Append an immutable recipient-retraction event and project status `recipient_retracted`. Preserve the original offer, acceptance decision, actor, timestamp, and roster revision. Record the retracting recipient actor and timestamp separately. Set `manager_review_required=false`. Do not edit the roster, shift assignments, attendance, time records, pay, or employee availability. Do not send notifications or contact staff; any later notification adapter remains explicitly mocked and separately authorized.

## Denials and invariants

- Offerer, unrelated employee, manager, or cross-venue principal cannot invoke recipient retraction.
- Pending-recipient, declined, withdrawn, manager-reviewed, and terminal offers cannot use this transition.
- Stale revision, naive timestamp, backdated timestamp, missing acceptance provenance, and duplicate/replayed event IDs are rejected.
- Manager review must reject a retracted offer even if a stale in-memory offer projection is supplied; persistence must check the append-only event in the same transaction as the manager decision (SQLite `BEGIN IMMEDIATE` or equivalent compare-and-swap).
- Event storage must be append-only. A later offer is a new offer ID; retraction never reopens the prior offer.

## Focused test plan for implementation

1. Named recipient retracts a valid accepted offer; accepted history remains intact and status becomes `recipient_retracted`.
2. Offerer and unrelated/cross-venue principals are denied.
3. Retracting before acceptance or after manager decision is denied.
4. Missing/invalid acceptance timestamp, naive/backdated time, and stale revision are denied.
5. Manager review racing with retraction has exactly one winning terminal transition; no stale approval can proceed.
6. Replayed event is idempotent only for exact same event identity/payload; conflicting event-ID reuse fails.
7. Assert roster snapshot, attendance, payroll, and notifications remain unchanged.

## Current implementation boundary

The current `backend/employee_shift_swap_offer.py` supports offer creation, recipient accept/decline, manager review, and offerer withdrawal. The existing domain transitions are projections and explicitly do not mutate a roster. This increment records the missing recipient-retraction contract only; it does not claim that the transition, transactional persistence, HTTP endpoint, or tests have been implemented.

## Dependencies / next increment

Inspect the current shift-swap persistence adapter and manager review transaction before implementing the transition. Add the event atomically and ensure manager review reads it within the same transaction. Then add isolated SQLite tests before exposing any authenticated self-service route. Continue synthetic-only use; no notifications, production worker data, or payroll effects.
