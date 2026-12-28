# 2026-12-28 — Transactional manager review of shift-swap offers

## Delivered increment
Persist the already-defined manager decision for a recipient-accepted shift-swap offer. This follows the sender-withdrawal persistence increment without repeating it.

## State and invariants
- Manager must be authenticated, have a trusted venue/staff/actor identity, hold an allowed manager role and the `staff.shift_swap.review` capability.
- The manager cannot be either participant in the offer.
- Only a `pending_manager` offer with `manager_review_required=true` is reviewable.
- The caller must supply the exact captured roster revision.
- Review timestamp must be timezone-aware and not precede the recipient's recorded acceptance.
- One review per venue/offer; unique event IDs; append-only review ledger.
- The offer projection and review evidence are written under one SQLite `BEGIN IMMEDIATE` transaction.
- Approval advances only to `manager_approved_pending_roster_change`; rejection advances to `manager_rejected`.
- Neither decision changes roster assignments, attendance, time records, pay, or notifications.

## Explicit non-goals
This is an offline SQLite domain adapter, not an HTTP endpoint. Approval is not execution of the swap. A separate, later transaction must revalidate both shifts, current roster revision, overlap/rest constraints and venue capacity before any roster mutation. No employee communications are sent.

## Verification
Focused local unittest suite: 8 tests covering approval/rejection, actor/participant authorization, venue isolation, stale revisions, duplicate event rollback, append-only evidence, and timestamp ordering. Run from `backend/` with the repository's normal Python test command once integrated with the complete repository environment.

## Next dependency
Implement the roster-change transaction as a separate milestone with dual-shift conflict checks and explicit approve-vs-withdraw/retract concurrency coverage. Do not expose this adapter through HTTP until authenticated API, CSRF, venue isolation and authorization gates are independently verified.
