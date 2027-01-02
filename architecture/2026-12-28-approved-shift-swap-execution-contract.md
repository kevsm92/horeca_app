# 2026-12-28 — Approved shift-swap execution: atomicity and conflict contract

Status: implementation boundary specification. No roster mutation is implemented by this document.

## Why this is the next increment

The current develop head persists sender withdrawal, recipient retraction, and manager approval/rejection in separate SQLite transactions. Manager approval ends at `manager_approved_pending_roster_change`; it deliberately does not alter roster assignments. The existing `backend/roster_shift_swap.py` is a pure draft preview that explicitly requires an atomic compare-and-swap persistence layer. Combining these pieces without a shared transaction would permit an approved offer to race with withdrawal/retraction or apply against a changed roster.

## Required execution operation

The future store operation must accept only a trusted manager principal, offer ID, exact expected roster revision, timezone-aware execution timestamp, and unique event ID. It must not accept venue, actor, participant IDs, or shift contents as authoritative caller fields; resolve these from the trusted principal and persisted offer/roster.

Within one SQLite `BEGIN IMMEDIATE` transaction:

1. Re-read the canonical offer row by `(principal.venue_id, offer_id)`; require `manager_approved_pending_roster_change`, a matching append-only manager approval, and the same expected revision.
2. Reject a manager who is either shift-swap participant. Verify the review capability and venue-scoped manager role again at the execution boundary.
3. Re-read both referenced shifts and the current roster snapshot from the same venue. Require both shifts to exist exactly once, remain assigned to the two recorded participants, and belong to the approved roster revision.
4. Re-run all applicable current constraints against the proposed reassignment: same-venue staff membership and active status; station/role qualification and station capacity; shift overlap; minimum rest gap; availability and approved absence conflicts; and any venue-configured roster rules. Use the existing rule implementations rather than duplicating or weakening them.
5. Apply only the two staff assignments, preserving each shift's time interval, station, break plan, and other fields. Increment the roster revision exactly once with a compare-and-swap predicate on venue and old revision.
6. Append a unique immutable execution event recording offer, actor, both shift IDs, old/new staff assignments, prior/new roster revision, decision provenance, and UTC timestamp. Update the offer projection to a distinct terminal `executed` state in the same transaction.
7. Commit only if every write succeeds. Any failed constraint, stale revision, unique-key collision, or failed CAS must roll back both roster and offer changes.

## Race semantics

- Execution vs sender withdrawal: the first transaction to commit wins. If withdrawal commits first, execution sees a terminal withdrawn offer and must not mutate the roster.
- Execution vs recipient retraction: same rule; retraction first prevents execution.
- Execution vs manager review: only a persisted approval can be executed. A rejection or missing review event is terminal/invalid.
- Two execution attempts: one succeeds; the other observes terminal state or stale revision. Never produce a second revision increment.
- Two offers referencing an overlapping shift set: the second transaction must re-read current assignments and re-run all conflicts; an earlier preview or approval is not a reservation of the shifts.

## Required focused tests before implementation is accepted

1. Happy-path swap preserves shift intervals and station fields, changes only the two staff assignments, and increments revision once.
2. Wrong venue, anonymous principal, missing capability, participant-as-manager, inactive/foreign staff, missing/duplicate shift IDs, stale offer revision, and stale roster revision all reject with no writes.
3. Overlap, insufficient rest, unavailable staff, approved absence, unqualified station, and station-capacity violations reject with no writes.
4. Duplicate event ID and injected failure after each write prove full transaction rollback.
5. Barrier-controlled two-connection races: execute vs sender withdrawal; execute vs recipient retraction; execute vs another execution; execute vs roster edit/publication. Exactly one compatible state transition may commit.
6. Append-only event UPDATE/DELETE attempts fail; no attendance, time records, pay, notifications, or employee communications change.

## Current implementation blockers

- The current shift-swap offer persistence module owns `shift_swap_offers`, while the existing roster swap module is preview-only. A verified shared roster persistence/CAS adapter and its canonical schema were not found in the inspected develop tree.
- The pure roster preview validates overlap but does not itself persist or establish that all rest, availability, absence, qualification, and station-capacity rules are wired into the same transaction.
- Therefore this increment specifies the transaction boundary only. It must not be exposed as an HTTP route or treated as a completed shift swap.

## Verification and release gates

This is documentation-only; no Python tests are claimed as run for this increment. The latest inspected Python CI run for develop head `92b94433442fc7f8f687dba62403c25912a8fb56` completed with failure. Resolve and verify that repository-wide CI failure before relying on broad test status. Keep all work on `develop`; do not merge to `main`. Synthetic identities only; no notifications, payroll effects, public API, paid services, or deployment.
