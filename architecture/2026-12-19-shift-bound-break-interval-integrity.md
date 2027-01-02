# 2026-12-19 — Shift-bound break interval integrity

**Milestone:** define the smallest safe change to prevent a break-start event from being paired with a break-end event belonging to another shift. This is a source-backed defect note, not an implementation claim.

## Verified source at inspected develop head

- `backend/workforce_break_intervals.py` currently keys its active-start and last-event maps only by `employee_id`.
- `BreakInterval` carries `employee_id`, start and optional end, but no shift identity.
- `backend/test_workforce_break_intervals.py` covers duration, open intervals, employee independence, duplicate/orphan events, timezone awareness, chronology and unknown event kinds. Its fixtures currently omit shift IDs.
- The latest develop head inspected for this milestone was `426b992569552dfcd7f486f7e8a1a4ca9dfe3732`. Recent commits already document the break event domain and employee self-service projection seam; this increment does not repeat those contracts.

## Required next implementation

1. Extend the trusted event input contract with a non-empty immutable `shift_id`. It must be resolved from the authoritative attendance ledger, never accepted as an untrusted client grouping hint.
2. Key active starts and chronology state by `(employee_id, shift_id)`. A start in shift A must never be closed by an end in shift B.
3. Include `shift_id` on each projected interval so employee and manager read models can retain provenance.
4. Require the caller to authorize and venue-filter the source event stream before projection. The helper remains a pure read model and must not query storage or infer venue ownership.
5. Keep an unmatched start unresolved even after the shift ends. Do not synthesize an end at scheduled shift end, midnight, or a later shift's start.
6. Reject missing/blank shift IDs, malformed employee IDs, naive timestamps, unsupported kinds, duplicate starts, orphan ends, and non-increasing timestamps within the same employee/shift stream.
7. Sort projected intervals deterministically by absolute start instant, employee ID, then shift ID.

## Focused regression cases

- Same employee, two shifts: start in A followed by end in B raises an orphan-end error for B and leaves A unresolved; it must not produce a cross-shift duration.
- Same employee, same shift: valid start/end pair produces the exact elapsed seconds.
- Same employee, separate shifts: independent open starts remain independently unresolved.
- Two employees on one shift ID do not share state.
- Chronology is checked per employee/shift pair, not globally across unrelated workers.
- Missing shift ID and timezone-naive timestamps fail closed.
- Existing duplicate-start, orphan-end, unknown-kind and exact-duration cases remain covered after fixture migration.

## Compatibility and rollout

This is an internal projection contract change. Update every producer/test fixture of the helper in one atomic change; do not silently default a missing shift ID or infer it from timestamps. Search all call sites before changing the signature. If persisted legacy events lack shift identity, keep them out of shift-bound duration calculations and expose them as unresolved legacy evidence pending an attributable reconciliation process. Never rewrite historical events.

## Verification and release gates

The repository's recent CI history records pytest collection/import-root failures, and this automation environment cannot execute the repository's Python test suite. Therefore this document intentionally makes no passing-test claim. Before implementation is considered complete, restore deterministic collection, run the focused interval tests and the full relevant backend suite on the exact candidate SHA, inspect CI logs, and verify no secrets or real staff data were added.

No HTTP endpoint, mobile punch, payroll calculation, employee scoring, automatic discipline, external communication, deployment, or real staff data is introduced. Synthetic-only; €0 additional spend.