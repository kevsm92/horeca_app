# 2026-12-19 — Manager review boundary for break-record corrections

## Scope
Define a narrow correction workflow for a factual break interval when an employee reports an error. This complements the shift-bound interval projection without changing source events or calculating payroll.

## Rules
- Original kiosk attendance events and their derived interval remain immutable. A correction is a separate, append-only proposal referencing the exact venue, employee, shift and affected event/interval identifiers.
- The employee may submit a reason and proposed factual replacement values for their own records; submission does not alter the official projection.
- A manager with an explicit venue-scoped workforce-correction capability may approve or reject. The requester cannot approve their own proposal.
- Approval records reviewer identity, decision time, reason, proposal revision and the exact source revision reviewed. Rejection preserves the original projection and records a reason.
- A correction must preserve timezone-aware instants, positive interval duration, shift binding and non-overlap with other break intervals for that employee/shift. Validation is repeated transactionally at approval against the latest attendance revision; stale proposals require resubmission/review rather than last-write-wins.
- No backdating of the audit decision, deletion, silent overwrite, bulk approval, or inference from scheduled shift boundaries. Proposed times may be historical only when transparently labelled as employee-reported corrections and approved with provenance.
- Downstream read models expose original facts, approved adjustment and current effective view separately. Payroll/export adapters must not consume this projection until legal, contract and approval controls are independently validated.
- Keep medical/absence diagnosis data out of this workflow. No sanctions, wage deductions, automatic lateness findings or employee scoring.

## Minimal state model
`DRAFT -> SUBMITTED -> APPROVED | REJECTED | WITHDRAWN`.
Only `SUBMITTED` is reviewable. Terminal decisions are immutable; a changed proposal creates a new revision linked to the prior proposal. A withdrawn or rejected proposal never changes the effective interval.

## Required focused tests before implementation
1. Employee can propose only own venue-scoped interval; cross-venue and other-employee references fail closed.
2. Requester cannot approve own proposal; unauthorized manager cannot decide.
3. Concurrent approval against a changed attendance revision is rejected as stale.
4. Approval preserves original event rows and creates a separate adjustment/audit record.
5. Rejected/withdrawn proposals leave the effective interval unchanged.
6. Invalid, zero/negative, timezone-naive, cross-shift or overlapping intervals cannot be approved.
7. Duplicate submission/decision retries are idempotent and do not create multiple effective adjustments.

## Dependencies and release gate
Requires authenticated employee principal binding, venue-scoped manager capability checks, append-only attendance persistence, transactional revision checks and an auditable correction store. This is a contract milestone only; no HTTP route or storage write is introduced here. Implement only after those dependencies are verified and run focused tests on the exact candidate SHA.

Synthetic-only; no payroll submission, real staff records, external communication, deployment or additional spend.
