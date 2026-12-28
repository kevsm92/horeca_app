# 2026-12-28 — Persist sender withdrawal of a shift-swap offer

## Scope
A distinct workforce increment: persist the existing sender-side domain transition. This complements, but does not duplicate, the recipient-retraction persistence slice.

## Behavior and invariants
- Only the authenticated offering employee may withdraw, using trusted principal venue/staff/actor identity.
- The offer must be in the same venue and still be pending recipient response or pending manager review.
- The exact captured roster revision is required; stale revisions and terminal offers are rejected.
- The offer projection update and a dedicated immutable sender-withdrawal ledger insert commit in one BEGIN IMMEDIATE transaction.
- Event IDs are unique; duplicate IDs or repeated withdrawal roll back without changing the offer.
- A separate ledger preserves the existing shift_swap_events.event_type CHECK constraint and recipient-retraction history.
- The accepted recipient decision, when present, remains in the payload as historical provenance.
- No roster assignment, attendance, time record, payroll, availability, or notification is changed.

## Boundaries
backend/employee_shift_swap_withdrawal_store.py is an offline SQLite domain adapter, not an HTTP endpoint. The caller must enable SQLite foreign keys and supply a trusted authenticated principal. It does not notify either employee or perform the eventual roster swap.

## Focused tests
The companion unittest module covers sender authorization, cross-venue denial, pending-recipient and pending-manager states, stale revision, duplicate event rollback, append-only ledger, and preservation of recipient acceptance.

## Remaining dependencies
Run the exact pushed commit through repository CI. Later, integrate manager approval and roster mutation against the same canonical offer row and transaction lock, with an approve-vs-withdraw race test. No public exposure, real staff data, or paid services.
