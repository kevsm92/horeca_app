# Staff break records and correction workflow — implementation contract

**Status:** architecture increment; not an enabled employee-facing or HTTP feature.  
**Date:** 2026-12-21 (Europe/Brussels)  
**Data policy:** fictional fixtures only. No payroll export, penalties, diagnosis, or mobile punches.

## Scope

Define the next bounded workforce-foundation slice: factual break start/end events attached to a scheduled shift, with an employee correction request and manager-reviewed resolution. This is separate from the already-described roster/KPI slice. It does not infer a break from schedule duration or presence.

## Domain contract

- `BreakEvent`: immutable event ID, venue ID, shift ID, actor staff ID, event kind (`break_started` or `break_ended`), occurred-at UTC instant, recorded-at UTC instant, venue IANA timezone, and source (`authorized_kiosk` or `manager_recorded`).
- `BreakCorrectionRequest`: request ID, venue ID, shift ID, requesting staff ID, referenced event IDs (or explicit missing-event reason), proposed factual correction, employee explanation, submitted-at instant, status, and resolution metadata.
- `BreakCorrectionDecision`: decision ID, request ID, manager actor ID, decision (`approved` or `rejected`), reason, decided-at instant, and resulting event IDs where approved.
- A correction appends an attributable decision and, if approved, compensating events. It never edits or deletes the original event.
- A shift may have at most one unmatched `break_started` event at a time. An end requires a matching start on the same shift. Enforce this transactionally within the venue.
- All timestamps are stored as UTC instants; render in the venue's IANA timezone. Preserve the submitted timezone/offset context for audit display. Reject ambiguous/nonexistent local-time input unless an explicit offset resolves it.

## Authorization and isolation

- Derive venue scope from the authenticated server-side principal, never from a client-supplied venue identifier.
- Staff may read their own break events and submit correction requests only for their own shifts.
- A manager with an explicit venue-scoped workforce permission may review requests in that venue. The requester cannot approve their own request.
- Every lookup and write must include the resolved venue scope. Cross-venue IDs return a non-disclosing not-found/forbidden response.
- Kiosk authentication and authorization are prerequisites for recording punches. No public endpoint, mobile punch flow, or anonymous write is specified here.

## Transactional invariants

1. Event append, idempotency record, and audit entry commit atomically.
2. Idempotency keys are scoped to venue and authenticated actor; replay returns the original result and cannot create a second event.
3. Concurrent break starts for one shift cannot both succeed; use a database constraint or serialized transaction, not a read-then-write check alone.
4. Approval is conditional on the request still being pending and the referenced shift belonging to the same venue.
5. Rejection preserves the original event history and the employee's request and reason.
6. No correction can silently turn a missing or unrecorded break into a verified physical break. The audit trail must distinguish recorded, employee-reported, manager-entered, and approved correction facts.

## Minimal acceptance tests for the implementation

- start then end on one shift succeeds; end without start fails;
- duplicate start with same idempotency key returns one event;
- concurrent starts yield exactly one success;
- a second unmatched start fails;
- cross-venue shift/event/request IDs cannot be read or mutated;
- staff A cannot read or correct staff B's records;
- a manager in venue A cannot review venue B's request;
- requester cannot approve their own correction;
- rejection leaves source events unchanged;
- approval appends provenance-linked correction events and preserves originals;
- UTC instants render correctly across a Europe/Brussels daylight-saving transition;
- ambiguous local wall-clock input without offset is rejected;
- no route accepts client-supplied venue scope as authority.

## Privacy and employment safeguards

Record only the minimum factual work-time events. Do not collect reasons containing medical diagnoses; absence/health records are outside this slice. Provide employees access to their own records and a correction/appeal path. Do not calculate sanctions, deductions, lateness scores, or inferred productivity. Retention, employee notices, works-council/collective-agreement requirements, and Belgian employment-law review remain prerequisites before production use.

## Delivery gate and dependency

The repository state inspected for this increment exposes only a README through the available repository file interface; no verified Python application, schema, test runner, or authenticated API source was available to extend or execute. Therefore this contract is documentation only, not a claim that break tracking is implemented. Next code increment requires recovering/inspecting the actual develop tree and test harness, then implementing the append-only SQLite domain service and focused tests before any route is exposed.
