# 2026-12-19 — Break interval shift-binding implementation gap

## Milestone

Identify and close one narrow workforce-foundation contract gap: derived break intervals must be bound to the exact shift, not merely to an employee.

## Verified baseline

Inspected `develop` at `2702d8fce081ee6c838e410b0587eb6eb5d6a22e`. The current `backend/workforce_break_intervals.py` accepts events with `employee_id`, `kind`, and timezone-aware `occurred_at`; its active-break map and chronological guard are keyed only by employee. The corresponding `backend/test_workforce_break_intervals.py` likewise uses events without a shift identifier. Earlier domain contracts in `architecture/2026-12-12-break-event-domain-contract.md` and the employee projection contract dated 2026-12-17 explicitly require pairing within the same shift.

This is a concrete implementation/contract mismatch: a break start associated with one shift could be paired with a later break end associated with another shift if the caller combines those events for the same employee. The current helper cannot detect that mismatch.

## Required next implementation

Extend the event input contract with a non-empty `shift_id`. Track active starts and last-event ordering by the composite key `(employee_id, shift_id)`. Include `shift_id` on each immutable `BreakInterval`. Do not change the caller's venue authorization responsibility; events must still be venue-filtered before projection.

Validation rules:
- reject missing/blank shift IDs;
- reject duplicate active starts only within the same employee/shift pair;
- reject an end without a start for that exact pair, even if another shift has an active break;
- keep per-pair strict chronological ordering;
- retain open intervals per pair without manufacturing an end;
- preserve deterministic result ordering by start instant, employee ID, then shift ID.

## Focused regression tests

1. A start on shift A followed by an end on shift B is rejected as an orphan end; shift A remains unresolved when projected independently.
2. Two shifts for the same employee may each have an open interval without being conflated.
3. Duplicate starts on one shift are rejected while a start on a different shift remains independent.
4. Missing shift ID fails closed.
5. Existing timezone-aware timestamp and duration behavior remains unchanged.

## Execution gate and safety

No source or test file was changed in this milestone. The repository has recorded pytest collection/import-root failures in recent workforce CI notes; this run did not have a checked-out Python 3.12 environment to execute the focused tests. Therefore this is a documented, source-verified defect and an actionable next slice, not a claim of a fix or passing tests. Do not expose this projection through HTTP until authenticated kiosk identity, venue/staff/shift ownership, idempotent append-only persistence, CSRF, capability authorization and tenant-isolation checks are verified.

Synthetic records only. No mobile punch path, payroll inference, automatic sanctions, or additional spend.
