# 2026-12-18 — Manager decision boundary for employee shift swaps

**Scope:** one workforce feature increment: define the manager's final decision transaction after both employees have consented. This complements, and does not repeat, the separate employee consent-withdrawal contract. Architecture only; no route or persistence adapter is enabled.

## Verified baseline and dependency

The latest inspected `develop` ref is `3f79e643b0efc809af55d2d58755b691264941c7`. The branch contains the roster/shift-swap domain and a prior contract requiring two-party consent before manager review. The 2026-12-18 consent-withdrawal contract makes withdrawal append-only and revision-bound. The repository's recent CI evidence documents a pytest collection/import-root failure; this run did not execute Python tests or claim a passing result.

## Decision preconditions

A manager may decide only when all of the following are true:

- The proposal is loaded by proposal ID **and** server-resolved venue.
- The principal is authenticated and has the explicit venue-scoped capability `staff.shift_swap.decide`; a generic manager label alone is insufficient.
- Both named participants have active consent records for the exact current proposal revision, exact shift IDs and captured shift revisions.
- The proposal remains `AWAITING_MANAGER`; neither participant has withdrawn consent.
- Both shifts still belong to the same venue and their current revisions equal the proposal's captured revisions.
- The proposed exchange passes current roster overlap and staffing constraints. Any working-time/rest rule is evaluated only by a separately validated policy module; absence of such a module is not interpreted as approval.

Do not accept venue, manager identity, participant IDs, shift IDs, approval status, or decision time from the request body.

## Atomic decision operation

Within one database transaction:

1. Load and lock the proposal within the server-resolved venue.
2. Check expected proposal revision, pending state, both current consents, and captured shift revisions.
3. Revalidate both shifts and the proposed roster result against current persisted state.
4. Conditionally transition to `APPROVED` or `DECLINED`, incrementing proposal revision with compare-and-swap semantics.
5. Append one immutable `MANAGER_DECISION` event: venue, proposal/revision, actor, decision, server UTC timestamp, consent event IDs, shift IDs/revisions, and a stable reason category (no free-text sensitive employee commentary).
6. Commit proposal state and event together. Any failed write rolls back both.

Approval authorizes a later explicit roster-publication operation; it does **not** itself edit shifts, publish a roster, create attendance events, alter time records, recalculate pay, or notify staff. Decline is terminal for that proposal revision. A new proposal is required for a changed exchange.

## Idempotency and race outcomes

- Require an idempotency key scoped to venue, actor and operation. Same key plus identical normalized payload returns the original decision; a changed payload conflicts.
- Manager decision racing employee withdrawal: exactly one transaction wins. If withdrawal commits first, the manager's expected revision is stale. If the manager decision commits first, withdrawal is rejected because the proposal is terminal.
- Manager decision racing shift edit: revision revalidation/CAS rejects the stale proposal; no approval against old shift details.
- Two managers deciding concurrently: one decision event and one state transition maximum. The losing request receives a conflict without leaking cross-venue proposal existence.
- Event-write failure leaves the proposal pending and eligible for a later retry; never a state/event split.

## Focused acceptance tests before implementation

1. Unauthenticated, wrong-venue, non-manager and missing-capability decisions are denied.
2. Decision is denied unless both participants consented to the exact proposal revision.
3. A withdrawal or consent change invalidates the manager's stale revision.
4. A shift revision change or overlap introduced after consent blocks approval.
5. Approval and event append are atomic; injected event failure rolls back state.
6. Concurrent manager decisions produce exactly one terminal decision and one event.
7. Idempotent identical retry returns the original outcome; key reuse with a different payload conflicts.
8. Declined/approved proposals cannot be decided again or reversed.
9. Approval does not mutate shifts, attendance, breaks, wages or published roster.
10. Audit event contains server actor/time and consent provenance, but no raw token, personal contact data or sensitive free text.

## Safety and release gates

This is an auditable consent workflow, not an assessment of Belgian working-time legality. Keep the roster unchanged until a separately authorized publication action. No external communications, mobile punches, employee scoring, automatic sanctions, wage adjustments or payroll submission. HTTP exposure remains blocked until session authentication, CSRF, venue isolation, capability authorization, secret hygiene and transactional persistence are verified. Synthetic data only; €0 spend.

## Outcome

One distinct manager-decision feature contract is recorded. No executable code or tests were changed or claimed in this increment. Next dependency: restore deterministic pytest collection, then implement the transaction and focused race/rollback tests against the verified Python persistence boundary.
