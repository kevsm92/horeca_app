# Employee shift receipt acknowledgement (domain increment)

Date: 2026-12-27  
Status: implemented pure domain decision + focused tests; persistence and HTTP exposure are not implemented. Synthetic identities only.

## Purpose and semantics

An employee may acknowledge that they have seen a specific published shift revision. This is a receipt/visibility record only. It must never be represented as acceptance of a shift, consent to a contract change, attendance, or clock-in. It creates no obligation or penalty for an employee who has not acknowledged.

## Domain contract

`backend/employee_shift_acknowledgement.py` validates an authenticated principal, server-derived venue and staff identity, shift ownership, published status, exact positive publication revision, stable acknowledgement/event identifiers, and an aware server timestamp. It returns an acknowledgement record and an attributed domain event. Timestamps are normalized to UTC.

The acknowledgement is bound to the exact shift ID and publication revision. A later roster publication creates a different revision; it must not rewrite the prior receipt.

## Persistence and API gates (not yet done)

- Persist the acknowledgement and append-only event in one transaction, with unique constraints on acknowledgement ID and event ID and a uniqueness key for (venue, staff, shift, publication revision).
- Make duplicate submissions idempotent by returning the existing acknowledgement only when the idempotency key and immutable payload match; reject key reuse with a different payload.
- Derive venue/staff/actor from the validated session and active membership, never from request data.
- Expose only to the employee and explicitly authorized manager roles; do not expose acknowledgement to peers.
- Keep acknowledgement optional; do not block publication, scheduling, payroll, or employee access on missing acknowledgement.
- On a newly published revision, preserve earlier receipts and prompt for the new revision without deleting history.
- Provide employee correction/dispute path for wrong attribution; preserve original event and append a correction event. Do not backdate.
- No notifications are sent by this increment.

## Validation

Focused tests cover own-shift scope, venue isolation, authentication/actor attribution, published-only state, exact revision and boolean-token rejection, aware timestamps, UTC normalization, and input immutability. Full repository CI is a separate gate; the latest observed run at this source head failed during pytest collection (147 collection errors), so no repository-wide green status is claimed.
