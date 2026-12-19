# 2026-12-20 — Break interval DST instant semantics

**Scope:** one workforce correctness increment: specify how break duration and event ordering behave across daylight-saving transitions. This is a contract note, not a claim that the projection has been changed.

## Verified baseline

Inspected `develop` at `3af2f03bafe191946fc1200ac9159546cbda90d7` and the current `backend/workforce_break_intervals.py` plus `backend/test_workforce_break_intervals.py`.

The projection now correctly requires `shift_id`, keys active intervals and chronology by `(employee_id, shift_id)`, rejects missing shift IDs and retains open intervals. The current tests cover shift binding, duplicate/orphan events, timezone awareness and exact ordinary-duration arithmetic.

The remaining edge case is elapsed-time semantics when two aware datetimes carry the same `ZoneInfo` instance across a DST offset change. Python subtraction/comparison with identical `tzinfo` objects can use wall-clock semantics rather than elapsed UTC instants. A break spanning a clock transition must be measured by instants, not by displayed local clock values.

## Required invariant

- Treat each accepted aware timestamp as an instant; convert to UTC before chronological comparison, duration calculation and deterministic chronological sorting.
- Preserve the original event instant. Local venue timezone is a presentation concern and must not rewrite or discard the UTC instant.
- Never infer a missing endpoint from scheduled shift boundaries.
- Keep the existing composite employee/shift key and caller responsibility for authenticated venue filtering unchanged.

## Focused regression cases for the next implementation slice

1. Spring-forward: a break from 01:30 UTC-offset +01:00 to 03:30 UTC-offset +02:00 is 60 elapsed minutes, not 120.
2. Autumn fallback: a break from the first 02:30 (+02:00) to the second 02:30 (+01:00) is 60 elapsed minutes, not zero.
3. Event ordering compares UTC instants when local wall-clock values repeat.
4. Existing same-shift pairing, cross-shift orphan rejection, open interval preservation, and timezone-naive rejection remain unchanged.
5. Result ordering is deterministic by UTC start instant, employee ID, then shift ID.

## Safe implementation boundary

The next code change should normalize each validated timestamp to UTC once at the projection boundary, then use normalized values consistently for `last`, active starts, interval fields and sorting. If callers need venue-local display, convert from the retained UTC instant at the presentation boundary. Update fixtures with `zoneinfo.ZoneInfo`; do not rely only on fixed-offset UTC tests.

## Verification and release gates

The latest repository history records pytest collection/import-root failures, and this run had no checked-out runtime in which to execute the focused Python tests. No test is claimed as run or passed. Implement only with the focused DST cases above, then verify the exact candidate SHA in CI after the existing collection blocker is resolved.

No HTTP exposure, mobile punch path, payroll calculation, real staff data, employee monitoring, external communication, deployment, or additional spend is introduced. Synthetic-only; €0.
