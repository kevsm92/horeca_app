# 2026-12-20 — Workforce break-correction workflow contract

Status: bounded architecture increment; specification only. No correction endpoint, persistence, or UI is implemented by this document.

## Purpose

Define a safe manager-reviewed correction path for factual kiosk break events. This follows the shift-scoped interval projection in PR #10 and avoids changing or deleting original attendance events.

## Request model

A correction request is scoped by the server-resolved venue, employee, and exact shift. It contains:
- stable request ID and idempotency key;
- requester identity and request timestamp assigned by the server;
- referenced original event IDs (or an explicit missing-event marker);
- proposed factual correction and employee-supplied reason;
- status: `pending`, `approved`, `rejected`, or `withdrawn`;
- expected revision for optimistic concurrency.

Do not accept a client-supplied venue as authority. The requester may request correction only for an employee/shift they are permitted to access. A manager reviewer must have an explicit correction-review permission in the same venue. The requester must not approve their own request.

## Review and application invariants

1. Original kiosk events are append-only and remain visible in the audit history.
2. Approval appends a separately identified correction event referencing the request and original event(s); it never rewrites source timestamps.
3. Rejection records reviewer, server timestamp, and a non-sensitive reason; it does not alter attendance.
4. Approval/rejection requires the expected request revision. A stale revision returns a conflict and changes nothing.
5. The correction event timestamp records when the correction was entered. If a historical effective time is proposed, retain it separately, label it as a claimed/corrected time, and preserve the original event time and provenance.
6. Missing evidence is not silently synthesized. A request can remain unresolved or be rejected; no batch approval or backdating shortcut.
7. Replaying the same idempotency key returns the existing outcome without appending a second correction.
8. All request transitions, decisions, and applied correction references are append-only audit events committed atomically with their state changes.

## Employee transparency and dispute handling

The employee can inspect their own original event, requested change, decision, reviewer, and timestamps, and may submit a follow-up dispute/request under venue policy. Access to another employee's records remains restricted. Do not expose diagnosis, inferred productivity, or unrelated HR/pay information through this workflow.

## Projection semantics

The break interval projection must consume a deterministic, already-authorized stream containing venue/employee/shift ownership. It must distinguish original events from approved correction events and reject ambiguous ordering, duplicate active starts, orphan ends, missing shift identifiers, and timezone-naive timestamps. An unresolved correction request has no effect on the projection. Open intervals remain open; they are not presumed complete.

## Minimal acceptance tests before implementation

- Cross-venue request and review attempts are denied without revealing whether foreign records exist.
- Employee can request only an authorized own-record correction; reviewer requires explicit permission and cannot self-approve.
- Duplicate idempotency key creates one request/correction.
- Stale revision cannot approve or reject.
- Rejection preserves the original projection.
- Approval appends a correction while retaining the original event and both timestamps.
- Historical claimed time is visibly distinguished from server-recorded correction time.
- Concurrent approvals yield exactly one applied correction.
- Missing/orphan/duplicate events fail closed; no automatic pass or payroll adjustment occurs.

## Deferred dependencies

Implementation requires inspection of the current attendance event persistence and transaction boundary, a verified authenticated Python application boundary, venue-derived authorization, and executable Python 3.12 tests. This workflow must remain offline/private until those controls are demonstrated. Kiosk-only clock actions remain in force; no mobile punches.

## Constraints

Synthetic records only. No payroll export/submission, wage deduction, automatic penalty, external notification, public API exposure, paid dependency, or deployment. Budget remains €0.
