# 2026-12-28 — Shift-swap terminal-action race acceptance

## Scope of this increment
Define the focused race gate between an offering employee withdrawing an offer, a recipient retracting acceptance, a manager recording a decision, and the manager applying an approved transfer. This is a separate acceptance slice from the already-present manager-review, sender-withdrawal, and roster-application adapters.

## Required serialized outcomes
All four commands must use the canonical `shift_swap_offers` row and SQLite `BEGIN IMMEDIATE` before reading the current state. Exactly one terminal transition may win for a given offer and captured roster revision.

| First committed action | Later action | Required result |
|---|---|---|
| Sender withdrawal | Manager review | Review rejected; no review ledger row |
| Recipient retraction | Manager review | Review rejected; no review ledger row |
| Manager approval | Sender withdrawal | Withdrawal rejected; approval evidence preserved |
| Manager approval | Recipient retraction | Retraction rejected; approval evidence preserved |
| Manager approval | Manager application | Application may proceed only with the same venue and roster revision |
| Manager application | Repeated application | Rejected; roster revision and audit count unchanged |

A losing command must roll back all writes. No loser may overwrite the winning offer status, append a second terminal event, mutate a roster, or emit a notification.

## Focused test design
Add deterministic sequential transaction tests first (they exercise the same state predicates without relying on timing):
1. Create a pending offer, withdraw it, then assert manager review fails and the review ledger remains empty.
2. Create and recipient-accept an offer, retract acceptance, then assert manager review fails and the retraction remains the only terminal event.
3. Manager-approve an offer, then assert sender withdrawal and recipient retraction both fail without changing approval evidence.
4. Apply an approved transfer, then assert both withdrawal and a second application fail and the roster revision increments exactly once.
5. For each losing action, compare the offer row, roster snapshot, and all relevant event-ledger counts before and after the rejected call.

A separate two-connection SQLite test should be added only if the repository's test harness supports deterministic lock coordination; do not use sleeps as a race proof. The transaction lock plus conditional state/revision updates remain mandatory regardless.

## Trust and operational boundaries
- Venue identity comes only from the authenticated principal; never accept a caller-selected venue as authority.
- The manager must be distinct from both swap participants and possess the explicit review capability.
- The exact captured roster revision is required at review and application.
- Application revalidates the offered shift owner, recipient overlap, valid timezone-aware intervals, and the venue-scoped roster snapshot in the same transaction.
- Audit ledgers remain append-only; rejected commands create no success event.
- This remains an offline SQLite domain workflow. No HTTP exposure, employee messages, attendance edits, payroll effects, or external side effects are authorized by this increment.

## Verification status
This file records a test acceptance plan only. The existing remote source and test modules were inspected, but this run did not execute Python tests or CI. Do not treat this plan as proof that the race cases pass. The next verification step is to implement the focused tests in the existing suite, run them against the exact develop head, and record the actual CI result before considering the slice complete.
