# 2026-12-19 — Shift-bound break interval implementation

## Scope
Implemented the previously documented defect: break events are now paired and chronologically validated within the composite employee/shift stream. The projected immutable interval retains shift provenance.

## Contract
- Every event must carry non-empty employee_id and shift_id.
- shift_id must be resolved from the trusted attendance ledger by the caller; this pure projection does not authorize or infer venue ownership.
- Starts, duplicate-start detection, orphan-end detection and chronological ordering are scoped to (employee_id, shift_id).
- An unmatched start remains open; no end is fabricated at shift end or midnight.
- Output ordering is deterministic by start instant, employee ID, then shift ID.
- Timezone-aware timestamps and known event kinds remain mandatory.

## Focused regression coverage authored
Completed duration/provenance, independent open intervals across shifts, cross-shift orphan end, duplicate start scope, missing shift ID, per-stream chronology, naive timestamps and unknown event kind.

## Verification limitation
The GitHub connector can inspect and write repository content but does not provide a checked-out Python runtime in this run. The updated unittest module was not executed here; this is not a passing-test claim. Run `python -m unittest backend.test_workforce_break_intervals` from the backend import root and the relevant backend CI suite before treating the change as verified. Audit any external producers before deployment; missing legacy shift IDs must remain unresolved rather than be inferred.

No HTTP exposure, mobile punches, payroll calculation, real staff data, external communications, deployment or paid services. Synthetic-only; €0 additional spend.
