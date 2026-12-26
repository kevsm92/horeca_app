# Staff shift-swap requests — architecture v1

Status: PROPOSED DOMAIN CONTRACT / NOT IMPLEMENTED
Date: 2026-12-26
Branch: develop
Scope: one bounded workforce-foundation increment; synthetic data only; €0 incremental spend.

## Purpose

Provide a controlled way for staff to request a swap of an already-published shift with another eligible staff member. A request is not a roster change: the published roster remains authoritative until an authorized manager approves an atomic, revision-checked replacement.

## Ownership and non-goals

- Main HORECA scheduling domain owns published shifts and roster revisions.
- HORECA Time remains the separate source of actual attendance from venue-bound shared kiosks.
- No mobile punches, payroll effects, external messages, automatic shift reassignment, or automated employment decisions.
- No employee may trade away another person's shift without that person's explicit consent.
- No sensitive reason, health diagnosis, family circumstance, or protected-characteristic data is required or modeled.

## Request model

shift_swap_requests:
- id: opaque stable request identifier.
- business_id and venue_id: derived from authenticated server-side scope.
- source_shift_id and source_shift_revision: published shift proposed for transfer.
- requester_staff_id: bound to authenticated principal.
- target_staff_id: optional until a named colleague is invited; never accepted as proof of consent.
- target_shift_id and target_shift_revision: optional shift offered in exchange.
- mode: TAKEOVER or EXCHANGE.
- state: DRAFT, AWAITING_TARGET, AWAITING_MANAGER, APPROVED, DECLINED, WITHDRAWN, EXPIRED, CONFLICTED.
- requester_consent_at, target_consent_at, manager_decision_at: server timestamps.
- created_at, updated_at, expires_at: server timestamps.
- request_revision: optimistic concurrency version.
- reviewed_by, decision_code and audit_correlation_id: provenance.

Consent is explicit and bound to the exact shift IDs and revisions. Any change to either shift after consent invalidates that consent and returns the request to CONFLICTED or requires fresh consent; it must never be silently carried forward.

## Eligibility and safety rules

1. Requester must be actively assigned to the source shift in the same venue.
2. Target must be active, venue-authorized and eligible for the role/station/certification requirements of the shift. Eligibility is a policy check, not a productivity score.
3. A TAKEOVER requires target consent. An EXCHANGE requires each participant's consent to the exact shift they will receive.
4. Check overlaps against all published shifts for each affected employee, including cross-midnight shifts and venue-local DST transitions.
5. Check configured rest/working-time policy as a warning or hard block only after the venue's applicable Belgian law, PC 302 collective agreements, work regulations and approved exceptions have been validated by competent reviewers. Do not hardcode a universal legal limit or infer exceptions.
6. If a legal/policy rule is not configured or its applicability is uncertain, show an explicit REVIEW_REQUIRED result and require manager review; do not report compliance.
7. No request may change an already-started or completed shift.
8. Requests expire at a configurable cutoff before shift start; expiration is a server-side state transition with audit provenance.
9. A declined or withdrawn request cannot be revived; create a new request.
10. Approval does not record attendance or create HORECA Time events.

## State transitions

- DRAFT -> AWAITING_TARGET or WITHDRAWN.
- AWAITING_TARGET -> AWAITING_MANAGER only after required target consent.
- AWAITING_MANAGER -> APPROVED, DECLINED, CONFLICTED or EXPIRED.
- EXCHANGE requests require both participants' consent before manager review.
- Terminal states are immutable. Re-submission creates a new request referencing the prior request.

## Atomic approval

Approval must run in one SQLite transaction:
1. Re-read both shift rows and their current revisions.
2. Verify both are still published, future, in the same authorized venue and unchanged since consent.
3. Re-evaluate employee eligibility, overlaps, station/role requirements and configured rest-policy checks.
4. Acquire a deterministic lock/order or use conditional updates to avoid deadlocks and write races.
5. Apply all affected employee assignments and increment the roster revision exactly once.
6. Append the roster audit event and shift-swap decision event.
7. Commit only if every check and write succeeds; otherwise rollback all changes and mark/report conflict through a separate safe transaction.

Use an idempotency key for manager approval. Duplicate approval returns the original outcome and never applies the swap twice. A stale roster revision returns conflict; it must not overwrite newer manager edits.

## API proposal — do not expose until security gates pass

- POST /api/v1/staff/me/shift-swaps
- GET /api/v1/staff/me/shift-swaps
- POST /api/v1/shift-swaps/{id}/consent
- POST /api/v1/shift-swaps/{id}/withdraw
- GET /api/v1/manager/shift-swaps
- POST /api/v1/manager/shift-swaps/{id}/review

All endpoints require authenticated active identity, server-derived venue membership, capability checks, CSRF/origin protection for cookie-authenticated mutations, idempotency and append-only audit. Staff may read only requests involving their own shifts; managers may read/review only within their authorized venue. Do not expose routes until session security, venue resolution, RBAC and negative tests are verified.

## Privacy and employee fairness

- Display only shift details necessary to decide on the swap.
- Do not require an explanation for declining or withdrawing.
- Do not rank staff by swap frequency, availability, lateness or acceptance rate.
- Do not infer consent from silence, roster viewing or a manager action.
- Do not send SMS, email, push or other external communications; any later notification adapter must remain mocked pending explicit approval.
- Retention, employee access and correction rights require Belgian employment/GDPR review before real use.

## Focused acceptance tests required before implementation

1. A staff member cannot request a swap for a shift they do not own.
2. Cross-venue, inactive, suspended and offboarded participants are rejected.
3. Target consent is required; exchange requires both parties' consent.
4. Changing a shift revision after consent invalidates approval.
5. Overlap checks include cross-midnight shifts and DST boundary cases.
6. A missing/unvalidated rest policy yields REVIEW_REQUIRED, not a compliance pass.
7. Two concurrent approvals cannot double-assign a shift; exactly one transaction succeeds.
8. A failure during the second half of an exchange rolls back the entire exchange.
9. Duplicate idempotency keys do not duplicate roster mutations or audit events.
10. A manager lacking roster-publish capability cannot approve.
11. Approval changes the roster only; no attendance or payroll record is created.
12. No external notification or mobile punch route is invoked.

## Dependencies and next step

Verify the actual Python roster persistence, revision checks, identity grants and test harness on develop before implementation. Then implement the pure eligibility/state-transition service and transaction-level swap operation with synthetic fixtures. Frontend UI belongs to the separate frontend workstream.

## Legal caveat

Belgian working-time and rest requirements, sector collective agreements (including PC 302 where applicable), work regulations, young-worker rules and any valid derogations must be assessed for the specific employer and employee category. This contract does not certify legal compliance and must not automatically penalize or reduce pay for any employee.
