# Workforce milestone: employee-requested time-record correction

**Date:** 2026-12-20  
**Scope:** One bounded design increment for the venue-scoped workforce foundation. This is a technical specification, not an implemented API or verified legal opinion.

## User outcome

An employee can flag an inaccurate recorded shift punch or break event and request a correction. The original event remains intact. An authorized manager reviews the request, records a reasoned decision, and the employee can see the outcome and raise a follow-up dispute. No automatic wage adjustment, penalty, or disciplinary action is produced.

## Domain model

- `time_event`: immutable event ID, venue ID, worker ID, event kind (`clock_in`, `clock_out`, `break_start`, `break_end`), occurred-at instant, IANA timezone, source (`approved_kiosk` or `manager_recorded`), recorded-at instant, actor ID, and provenance reference.
- `correction_request`: immutable request ID, venue ID, worker ID, target event ID, proposed occurred-at instant, employee explanation, submitted-at instant, status, and optimistic version.
- `correction_decision`: append-only decision ID, request ID, manager actor ID, decision (`approved` / `rejected` / `needs_information`), reason, decided-at instant, and request version.
- `time_event_adjustment`: append-only approved adjustment referencing the original event, request, decision, corrected instant and timezone. It never overwrites the original event.
- `employee_response`: optional append-only employee acknowledgement or dispute referencing a decision.

All identifiers are opaque. Every record is venue-scoped. Absence records and medical information are outside this workflow.

## State machine

`draft -> submitted -> needs_information -> submitted -> approved | rejected`

A submitted request may also be withdrawn by its author before a manager decision. A decided request is terminal; a further challenge creates a new linked request rather than editing history. `needs_information` is not approval. No transition may silently convert missing or rejected evidence into an approved adjustment.

## Authorization boundary

1. Employee reads only their own time events and requests in the server-resolved venue.
2. Employee may submit a request only for an event belonging to them and that venue.
3. Manager must hold an explicit venue-scoped time-record review grant; a generic staff role is insufficient.
4. Venue ID is derived from the authenticated server-side principal, never trusted from request JSON.
5. Cross-venue IDs return a non-enumerating not-found response.
6. All writes require authenticated sessions, CSRF protection for cookie-authenticated browser requests, authorization on every operation, and optimistic version checks.

This specification does not authorize public exposure until the repository's HTTP authentication, CSRF, session revocation, RBAC and tenant-isolation controls are implemented and tested.

## Invariants

- Original punch and break events are immutable; corrections append an adjustment.
- The event's original occurred-at value, timezone and provenance remain auditable.
- Proposed timestamps must be valid instants and valid IANA timezone identifiers; ambiguous local wall times must be resolved explicitly rather than guessed.
- A manager cannot approve their own request if they are also the requesting worker.
- Concurrent decisions use compare-and-swap on request version; exactly one decision can win.
- Rejection requires a reason. Approval requires a reason and a target event still in the same venue/worker scope.
- A correction never edits another event or implicitly creates a missing punch.
- No payroll export, deduction, penalty, lateness finding or disciplinary action is triggered by this workflow.
- Audit records identify actor, action, timestamp and before/after references without copying unnecessary employee explanations into general operational logs.

## Minimal API contract (future, authenticated only)

- `POST /api/v1/me/time-correction-requests`: target event, proposed instant, timezone, explanation.
- `GET /api/v1/me/time-correction-requests`: own requests and decision history.
- `POST /api/v1/manager/time-correction-requests/{id}/decision`: decision, reason, expected version.
- `POST /api/v1/me/time-correction-requests/{id}/dispute`: employee response to a decision.

Request bodies must reject client-supplied venue, worker, manager, actor, decision timestamp and audit fields. Responses expose only the authenticated worker's own records or records the manager is authorized to review.

## Focused acceptance tests required before implementation is considered complete

1. Employee A cannot read, submit against, or dispute Employee B's event.
2. A manager without the venue-scoped review grant cannot decide a request.
3. A valid correction appends an adjustment and leaves the original event byte-for-byte unchanged.
4. A rejected request has no adjustment and requires a reason.
5. A manager cannot approve their own request.
6. Two concurrent decisions using the same version yield one success and one conflict; only one decision/adjustment exists.
7. A stale event ID, cross-venue ID, invalid timezone or unresolved ambiguous local time is rejected safely.
8. Employee dispute creates a linked record and does not rewrite the decision.
9. No payroll, wage, penalty or disciplinary side effect is emitted.
10. Audit provenance is retained while unrelated HR/health fields are neither queried nor serialized.

## Implementation dependencies and limitations

The current reachable GitHub evidence exposed the repository README and branch names, but not a browsable source tree or executable test environment in this run. The README describes an operational KPI slice and explicitly says it is framework-neutral and has no public HTTP endpoint. Therefore no Python implementation or tests are claimed here. Before coding, recover and inspect the latest `develop` source and its tests, then integrate these records with the existing time-event model rather than creating a parallel workforce store. Belgian working-time rules, applicable horeca collective agreements, work regulations, retention and employee information/appeal requirements need qualified, current review before production use.

**Safety and cost:** synthetic data only; €0 spend; no payroll submissions, external communications, public endpoint, or live integrations.
