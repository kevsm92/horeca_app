# 2026-12-18 10:00 — Manager review of employee availability requests

**Milestone:** specify one bounded workforce feature: a manager's auditable approve/decline decision for an employee-submitted availability change. This is a new transaction contract, not a shift-swap workflow and not a roster publication.

## Verified baseline

- Repository: `kevsm92/horeca_app`; target: `develop`.
- Pre-change develop head: `cd4ba227058212a8e9f2cfaedfd5d967e878ebd5`.
- Existing repository includes staff availability, roster revision/publish, identity, profile-correction and shift-swap domains. Recent workforce milestones cover employee break visibility, shift-swap consent withdrawal, manager shift-swap decision, and membership offboarding. This contract does not repeat those.
- Existing docs identify pytest collection/import-root failures. This GitHub-only execution has no local runtime; no test result is claimed.

## Request semantics

An availability request is an employee-authored proposal to change future availability preferences. It is not a leave/absence request, a sick-leave record, an attendance correction, a shift swap, or a published roster edit.

Each immutable request revision records:
- request ID, venue ID and employee ID;
- effective-from date and IANA timezone;
- normalized weekly availability intervals or dated exceptions;
- optional employee-authored neutral note with strict length limit (no medical or sensitive HR narrative);
- server-issued creation timestamp and revision;
- current review state: `PENDING`, `APPROVED`, `DECLINED`, or `WITHDRAWN`.

Do not infer diagnosis, protected characteristics, motivation, reliability or performance from availability patterns. Do not silently overwrite an earlier request.

## Manager decision authorization

The command must derive venue and actor from the authenticated server principal. Require explicit venue-scoped capability `staff.availability.review`; a generic manager role is not sufficient. Load the request by both request ID and resolved venue. Require an expected request revision and a pending state. The target employee must be an active member of that venue. Reject client-supplied actor, venue, employee, review timestamp or resulting state.

The reviewer must not approve their own request unless an explicit, independently reviewed policy permits it; default behavior is deny self-review. HR-only data and absence details are outside this command.

## Atomic decision transaction

Within one database transaction:

1. Lock or compare-and-swap the request at the expected revision.
2. Revalidate venue membership, pending state, reviewer capability and self-review restriction.
3. Transition to `APPROVED` or `DECLINED` and increment the request revision.
4. Append one immutable decision event containing venue, request/revision, employee, server-derived reviewer, decision, server UTC timestamp and a controlled reason category.
5. Commit request state and event together; an event-write failure rolls back the state transition.

Approval changes only the employee's approved availability preference projection from the effective date. It does not modify existing shifts, publish a roster, create absence, change attendance, calculate pay or guarantee future scheduling outcomes. A roster manager must still consider approved preferences when explicitly creating/publishing a later roster revision.

Decline leaves the previously approved availability unchanged. The employee may submit a new revision; the declined request itself remains immutable.

## Concurrency and idempotency

- Require an idempotency key scoped to venue, reviewer and operation.
- Identical retry returns the original decision; reuse with a different request/revision/decision conflicts.
- Concurrent decisions yield at most one terminal decision event.
- Employee withdrawal racing manager decision serializes on request revision/state: withdrawal-first makes the manager revision stale; decision-first makes withdrawal terminally invalid.
- Employee submission of a replacement revision cannot mutate a pending or decided revision in place.
- A venue membership deactivation racing review invalidates the review unless the request is explicitly retained for a separately authorized HR process; ordinary operational managers must not see that HR process.

## Focused acceptance tests required before implementation

1. Unauthenticated, foreign-venue, non-capable and inactive-membership requests are denied without cross-venue existence disclosure.
2. Reviewer identity and venue are server-derived; forged body fields are ignored or rejected.
3. Employee cannot review their own request by default.
4. Only pending requests at the exact expected revision can be decided.
5. Approval updates only the effective availability projection; existing shifts, roster publication, punches, breaks and pay remain byte-for-byte unchanged.
6. Decline preserves the prior approved availability.
7. State transition and immutable event append roll back together on injected persistence failure.
8. Concurrent manager decisions create one terminal event; idempotent retry is stable and key/payload mismatch conflicts.
9. Withdrawal-versus-decision race has one serialized outcome.
10. Audit event contains reviewer provenance and server time, not raw session tokens, contact details or sensitive free text.
11. Employee read access is limited to their own request and decision; manager read access is venue/capability scoped.
12. No external notifications, payroll actions, mobile punches, automatic discipline or public HTTP exposure occur.

## Implementation and safety gates

Implement only after deterministic pytest collection is restored and the existing availability store/API shape is inspected in full. Keep this workflow distinct from sick leave: if an absence feature is later introduced, store only the minimum permitted status/date fields in a separate restricted domain, never diagnosis in availability notes. Any Belgian working-time or collective-agreement implications must be validated independently; approval of a preference is not a legal compliance determination.

**Outcome:** a new, testable manager-review contract is specified. No executable source changed and no tests were run in this milestone. Synthetic data only; €0 spend; no communications, payroll submission, account changes or deployment.