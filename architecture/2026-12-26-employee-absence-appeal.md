# 2026-12-26 — Employee appeal for rejected absence requests

## Scope

Adds a pure Python domain transition for an employee to appeal one rejected absence request. This is separate from the manager's original decision and does not change the original request's rejected status or revision.

## Rules

- Authentication and trusted principal-derived venue, employee and actor identities are required.
- An employee may appeal only their own request in the same venue.
- Only a currently rejected request can be appealed; the supplied revision must match the request's current revision.
- A request may have at most one appeal. Storage must enforce this with a venue/request uniqueness constraint in the same transaction as the event write.
- Appeals use a small controlled reason-code set: DATE_RANGE_ERROR, PROCESS_CLARIFICATION, DECISION_REVIEW. No free-text explanation, diagnosis, medical certificate, health category or attachment is accepted.
- The appeal is a separate pending_review record with a server timestamp and revision 1. Its append-only event records the authenticated actor.
- The original rejection is preserved. No appeal transition triggers roster publication, payroll, wage changes, notifications or disciplinary action.

## Verification

backend/test_staff_absence_appeal.py covers ownership, venue isolation, authentication, rejected-only state, revision conflict, duplicate prevention, malformed identity, reason-code allowlisting, timezone-aware timestamps, and non-mutation / omission of sensitive source fields.

Local focused result: **6 tests passed** using Python unittest on 2026-12-26. This is domain-policy verification only; it is not an HTTP endpoint or persisted workflow.

## Integration blockers

Before exposure: implement atomic persistence for appeal plus event, a unique constraint on (venue_id, request_id), authenticated employee route with server-derived identity and CSRF protection, employee self-read, manager review authorization and independent reviewer checks. Establish lawful retention and employee transparency for the actual employer/joint committee. No diagnosis or medical narrative should enter the appeal record. Synthetic data only; €0; no payroll, external communications, deployment or real staff data.
