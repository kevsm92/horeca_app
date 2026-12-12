# 2026-12-12 — Employee self-service shift interval integrity

The employee self-service projection now rejects owned shift records whose absolute end instant is equal to or earlier than the start instant. Both timestamps are parsed as timezone-aware ISO-8601 values and compared in UTC; this correctly handles repeated local clock times during daylight-saving fall-back.

Foreign-venue and other-employee rows remain filtered before timestamp parsing. The projection remains allowlist-based and exposes only the employee's own operational records. Invalid intervals fail closed; no automatic correction or inferred duration is applied.

Verification: five isolated timestamp-order cases were executed against the UTC comparison rule (positive, zero, negative, DST fall-back offsets, and naive timestamp). A focused repository unittest file was added. The full repository pytest workflow remains red at collection; the focused committed test has not yet been executed in the repository environment.

Next: run the focused self-service projection tests in clean Python 3.12, then repair pytest import/package collection without excluding tests.
