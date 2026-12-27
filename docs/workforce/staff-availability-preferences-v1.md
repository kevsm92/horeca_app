# Staff availability preferences — domain increment v1

**Date:** 2026-12-27  
**Status:** implementation-ready domain contract; not an implemented or exposed API  
**Branch target:** develop  
**Data policy:** synthetic fixtures only; €0 incremental spend

## Scope

Add a staff self-service workflow for submitting availability preferences for future roster periods. This is distinct from a shift-swap request and does not change a published roster. A preference is a planning input, not a guarantee of work or a contractual change.

This increment deliberately stops at the domain boundary. The inspected repository documentation describes a Python modular-monolith direction but does not establish a verified authenticated Python HTTP application, persistence implementation or executable test harness. Do not expose routes or create live staff records until those prerequisites are verified.

## Record

An availability submission contains:

- opaque request_id, staff_identity_id, business_id and venue_id;
- period_start and period_end as local calendar dates, plus the venue IANA timezone captured at submission;
- one or more weekly recurring windows and/or dated exceptions, each with weekday/date, local start/end time and an explicit ends_next_day flag;
- optional preference classification (AVAILABLE, UNAVAILABLE, PREFERRED) and a short, bounded note that must not solicit medical, family or other sensitive explanations;
- status, monotonically increasing revision, submitted_at_utc, and actor/audit references;
- manager decision (ACKNOWLEDGED, NEEDS_CLARIFICATION, DECLINED_FOR_PLANNING) with reason code and timestamp.

Do not store diagnosis, protected-characteristic inference, continuous location, or employee scoring. A manager acknowledgement records receipt; it does not promise a shift.

## State machine

DRAFT -> SUBMITTED -> ACKNOWLEDGED | NEEDS_CLARIFICATION | DECLINED_FOR_PLANNING

A clarification response creates a new revision and returns to SUBMITTED. A submitted revision is immutable. A withdrawn request is represented by a separate WITHDRAWN event and cannot erase the prior submission or manager decision. A new period or changed preference creates a new revision/request, never an in-place rewrite.

## Invariants

1. Resolve the staff identity and venue from the authenticated server-side principal. Ignore or reject client-supplied tenant identifiers.
2. Require an active staff identity and an effective self-service capability for the same venue. Managers may review only requests within their explicitly granted venue scope.
3. Availability submissions never create, publish, amend or cancel shifts. Roster changes remain a separate manager-authorized, revision-checked workflow.
4. Store local time plus the IANA timezone and resolved UTC offset/instant where applicable. Reject nonexistent local times during DST spring-forward; require an explicit offset/fold choice for ambiguous fall-back times. Preserve the submitted local intent.
5. Reject invalid date ranges, zero-length windows, malformed overnight windows and overlapping contradictory windows in the same revision. Do not silently normalize user input.
6. Use idempotency keys for submission and review commands. Enforce unique (venue_id, staff_identity_id, idempotency_key) and optimistic revision checks in one transaction.
7. Append an audit event for submission, withdrawal, clarification and manager decision. Audit events record actor, venue, action, request/revision, server timestamp and reason code; do not copy free-text notes into logs.
8. Employee self-service reads are limited to the employee's own requests. Manager reads are venue-scoped and omit unnecessary personal details.
9. No automated penalty, ranking, disciplinary inference or negative wage/shift consequence may be derived from preferences or manager decisions.
10. Retention and employee transparency must be configured and legally reviewed before real workforce data is enabled.

## Proposed Python service boundary

- submit_availability(principal, payload, idempotency_key)
- list_my_availability(principal, period)
- withdraw_availability(principal, request_id, expected_revision)
- list_venue_availability(manager_principal, period)
- review_availability(manager_principal, request_id, expected_revision, decision, reason_code)

These are service contracts, not HTTP routes. A future versioned API may wrap them only after authentication, CSRF/origin protection, server-derived venue context, RBAC, transactional audit persistence and negative tests are verified.

## Focused acceptance/test vectors

- Employee A can submit and read only their own request; employee B cannot read or withdraw it.
- A manager for venue X cannot list or decide requests for venue Y.
- A client-supplied venue or staff identity cannot redirect a request.
- Replayed submission/review idempotency keys produce one state transition and one audit event.
- Concurrent decisions against the same revision allow one winner; the stale command receives a conflict and causes no partial write.
- DST nonexistent and ambiguous local times are rejected unless explicitly resolved; overnight windows retain their intended local dates.
- Contradictory/overlapping windows and invalid period boundaries are rejected without mutation.
- Withdrawal preserves the submitted revision and audit history.
- A manager acknowledgement does not mutate any shift or imply a guaranteed assignment.
- Free-text notes are bounded and explicitly warn users not to include medical or sensitive details; logs contain no note contents.
- No mobile punch, payroll, notification, external message or live employee-data path is introduced.

## Dependencies and next implementation step

1. Verify and implement the existing staff identity/grant and venue authorization foundation.
2. Verify Python persistence and transactional audit storage.
3. Add pure validation/state-transition tests for this contract.
4. Only then add authenticated self-service and manager review adapters.

Belgian employment-law, applicable horeca collective-agreement, works-council and GDPR review is required before enabling this workflow with real employees. In particular, determine purpose, transparency, access, retention and whether availability preferences may lawfully be considered in the venue's roster process. This document is not legal advice or a compliance certification.
