# 2026-12-18 — Employee shift-swap consent withdrawal transaction

**Milestone:** define the transactional boundary for withdrawing an employee's consent from a pending shift-swap proposal.  
**Status:** architecture-only increment; no route or persistence adapter is enabled.

## Verified baseline

At inspected `develop` head `a85eab541fb76b99fc17eb0e1fd2c8f6fc927612`, `backend/roster_shift_swap.py` provides a manager-only draft preview with venue/revision checks and overlap validation. Its tests are present in `backend/test_roster_shift_swap.py`, but repository-wide Python CI is failing at pytest collection/import time. The existing `docs/architecture/staff-availability-and-swap-v1.md` defines two-party consent before manager review; it does not specify consent withdrawal races.

## State model extension

A proposal may be in `PROPOSED` while either required consent is absent, or `AWAITING_MANAGER` after both current consents exist. A consent record is immutable and bound to:
- proposal ID and proposal revision;
- employee ID and venue ID;
- exact shift IDs and their captured revisions;
- explicit `CONSENTED` decision and server UTC timestamp.

Withdrawal is a new append-only event, not an update or deletion of the original consent. The effective consent projection is withdrawn for that proposal revision. Withdrawal is allowed only while the proposal is `PROPOSED` or `AWAITING_MANAGER` and before a manager decision commits.

## Atomic withdrawal operation

The authenticated employee endpoint must derive employee and venue from the server principal. In one database transaction:

1. Load proposal using both proposal ID and resolved venue; verify caller is one of its two named participants.
2. Require exact `expected_proposal_revision`, pending state, and an active consent by this employee for this exact proposal revision.
3. Conditionally advance proposal revision and return state to `PROPOSED`; invalidate any manager-review eligibility derived from the previous revision.
4. Append a `CONSENT_WITHDRAWN` event containing proposal, employee, venue, previous/new revision, server actor, server UTC time and referenced original consent event ID.
5. Commit state transition and event together; any failure rolls back both.

A duplicate request with the same venue/principal-scoped idempotency key and identical normalized payload returns the original withdrawal result. Reusing the key with a different proposal or revision is a conflict. A missing or foreign-venue proposal must not disclose its existence.

## Race handling

- Two withdrawal requests against the same proposal revision: at most one transition and one withdrawal event succeed.
- Withdrawal racing manager approval: serialize on the proposal revision/state. If withdrawal commits first, manager approval against the old revision fails. If approval commits first, withdrawal fails as terminal; it must not reverse the manager decision.
- Withdrawal racing second-party consent: the proposal revision CAS ensures consent is either included in the new revision or rejected as stale; no stale consent may silently restore `AWAITING_MANAGER`.
- Shift edits after consent invalidate the proposal's captured shift revision. Re-consent requires a new proposal revision and fresh explicit consent from both parties.
- No silent timeout, inferred consent, auto-approval or automatic shift reassignment is permitted.

## Focused acceptance tests required before implementation

1. Participant can withdraw only their own active consent in the same venue.
2. Nonparticipant, foreign-venue principal, unauthenticated principal and stale revision are denied.
3. Withdrawal preserves the original consent event and appends exactly one attributed withdrawal event.
4. Duplicate identical idempotent retry produces no duplicate event; key/payload mismatch conflicts.
5. Event insert failure rolls back the proposal revision/state transition.
6. Concurrent withdrawal/approval and withdrawal/second-consent races yield one valid serialized outcome.
7. Approved or declined proposals are terminal; withdrawal cannot reverse them.
8. Neither proposal nor consent events alter the roster, attendance, time records, pay, or employee eligibility.
9. Employee A cannot withdraw employee B's consent, even within the same venue.

## Safety and implementation gate

This is a consent workflow only. It must not notify employees externally, publish roster changes, create attendance events, or imply that Belgian working-time/rest compliance has been assessed. Minimum rest and working-time validation remains a separately reviewed policy dependency. Do not expose HTTP endpoints until session authentication, CSRF, venue isolation, capability authorization and idempotent transactional persistence are verified.

## Run outcome

One new, narrowly scoped workforce feature contract has been recorded. No executable code or tests were changed or claimed. Exact-head CI remains red (push run 448 and PR run 449, both on `a85eab541fb76b99fc17eb0e1fd2c8f6fc927612`); resolve the pytest collection/import-root blocker before implementing this transaction. Synthetic data only, €0 spend, no external communications or deployment.
