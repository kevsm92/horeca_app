# 2026-12-28 — Persist shift-swap recipient retraction atomically

## Scope
Add an offline SQLite persistence boundary for the already-implemented recipient retraction domain transition. This is one focused workforce increment, not a public API.

## Invariants
- Venue and employee identity come from the trusted authenticated principal; reads and writes are venue-scoped.
- Retraction is permitted only to the named recipient for an accepted offer still in `pending_manager`, with the exact captured roster revision.
- The accepted event remains intact; retraction is appended as a distinct immutable event and the offer projection changes in the same `BEGIN IMMEDIATE` transaction.
- Event IDs are unique. Replayed/conflicting event IDs fail and the entire state transition rolls back.
- Event rows reject UPDATE and DELETE via SQLite triggers.
- No roster assignment, attendance, time record, payroll, availability, or notification is changed.

## Implementation boundary
`backend/employee_shift_swap_store.py` provides schema initialization, creation, employee-only read and recipient retraction persistence. It is an offline store module, not an HTTP endpoint. The caller must enable SQLite foreign keys and supply a trusted principal. Manager-review persistence must later use the same canonical row and transaction lock; a separate manager route must not approve stale in-memory offer data.

## Focused tests
The companion unittest suite covers successful persistence/history preservation, employee/venue authorization, stale/repeated transitions, event-ID replay rollback, append-only enforcement, read isolation and timestamp/actor provenance.

## Remaining dependencies
Run the repository Python CI against the pushed commit and inspect its exact result. Before public exposure, integrate manager review with the same transactional row lock and append-only event ledger, then add a concurrent approve-vs-retract test. No staff notifications, production data, or paid services.
