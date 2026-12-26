# Staff availability requests v1

Status: implementation-ready domain contract; not an implemented endpoint
Date: 2026-12-23
Target branch: develop
Scope: one workforce-foundation increment — employee-submitted recurring or date-bounded availability constraints for manager roster planning.

## Purpose and boundary

Allow a synthetic staff member to tell the venue when they are available or unavailable. This is planning input, not a shift, attendance event, leave entitlement, or promise that a requested pattern will be honored. Published roster data remains authoritative for scheduled work. Actual attendance remains owned by the separately bounded HORECA Time kiosk domain.

Do not collect reasons, diagnoses, family details, location, or other sensitive explanations. A request may state only a date/time interval, preference kind, optional short non-sensitive note, and requested effective range. Do not model sickness or statutory leave here; those require a separate restricted workflow and legal review.

## Domain contract

Availability request fields:
- opaque request_id; server-derived business_id and venue_id
- employee_id bound to the authenticated staff principal (never accepted from the request body)
- kind: AVAILABLE, UNAVAILABLE, or PREFERRED
- start_at and end_at as timezone-aware instants; require start_at < end_at
- venue_timezone snapshot (IANA identifier) for display and local-calendar interpretation
- recurrence: NONE or a bounded weekly pattern with explicit local weekdays, local start/end times, effective_from/effective_until and an IANA timezone; no unbounded recurrence
- optional note with a strict length limit and no requirement to provide a reason
- state: SUBMITTED, APPROVED, DECLINED, WITHDRAWN, SUPERSEDED
- request_revision, created_at, updated_at, submitted_by, reviewed_by, reviewed_at, review_note, and audit correlation ID

All timestamps are stored as UTC instants; recurring local wall-clock rules retain the IANA zone so daylight-saving transitions are interpreted explicitly. Reject nonexistent local times; resolve ambiguous local times only with an explicit fold/offset policy. Never silently shift a request across a DST boundary.

## Lifecycle and concurrency

SUBMITTED may transition to APPROVED, DECLINED, or WITHDRAWN. A later change is a new revision linked to the prior request; never rewrite a reviewed request. Manager review records the reviewer, server timestamp, decision and optional concise note. A staff member may withdraw only their own SUBMITTED request. An approved request may be superseded by a new request but not silently deleted.

Mutations require an expected request_revision and an idempotency key. Apply state transition, revision increment and append-only audit event in one database transaction. A stale revision returns conflict without mutation. Duplicate idempotency keys return the original result. Review and withdrawal races must yield exactly one valid terminal transition.

Availability requests never mutate a published shift. The roster planner may display approved requests as constraints/preferences, but must separately detect existing published-shift conflicts and require an explicit manager resolution. Approval does not automatically cancel, create, or change shifts.

## Authorization and privacy

- Staff: create and read their own requests; withdraw their own pending request; no access to another employee's records.
- Venue manager with roster capability: read requests for the authorized venue and review submitted requests.
- HR-sensitive capabilities are not required and must not be granted by this feature.
- Resolve tenant and venue from the authenticated server-side principal. Reject client-supplied tenant identifiers as authorization evidence.
- Default deny; enforce active employment episode, current venue membership, capability and grant effective interval on every request.
- Do not expose this contract over HTTP until authentication, CSRF/origin protection, server-side venue resolution, RBAC and negative tests are verified.
- Retain only the request and decision history required by an approved venue policy; do not infer protected characteristics or rank employees.

## Validation rules

1. Require valid IANA timezone and bounded effective range.
2. Require end after start and enforce a configurable maximum interval length.
3. Detect overlapping contradictory requests for the same employee; return a clear conflict rather than silently merging.
4. For recurring patterns, validate each local interval and bounded horizon; materialize occurrences only for planning queries.
5. Reject malformed, oversized or control-character notes; note is optional and never a decision criterion.
6. Do not permit a request to claim attendance, clock-in/out, a break, or statutory leave.
7. Do not treat unavailable or missing request data as AVAILABLE.

## Focused acceptance tests required before implementation

- Staff A can submit and read their own request; Staff B cannot read, alter or withdraw it.
- A manager can review requests only within the manager's authorized venue.
- A client-supplied employee, business or venue ID cannot change the server-bound owner or scope.
- Invalid timezone, reversed interval, out-of-range recurrence and nonexistent DST wall time are rejected.
- Ambiguous DST wall time follows the documented explicit fold/offset policy.
- Duplicate submission/review idempotency key does not create duplicate requests or audit events.
- Two concurrent reviews using the same revision result in one transition; the loser receives a conflict.
- A withdrawn request cannot later be approved; a reviewed decision cannot be overwritten.
- Approval does not alter a published shift or create an attendance record.
- Cross-venue, suspended identity, expired grant and unauthorized capability cases fail closed.
- Audit failure or transaction failure leaves no partial request/review mutation.
- No sensitive reason, health diagnosis, continuous location, automated employee score or external notification is stored or emitted.

## Dependencies and next step

Implementation depends on the still-unverified Python persistence/API/authentication stack and staff identity/role-grant tables described in `role-specific-frontends-and-horeca-time-v1.md`. First implement the venue-scoped persistence and pure authorization policy; then add the request state machine and its transaction tests. Keep this document as a contract only until those dependencies and tests exist. No live staff records, messages, paid services or deployment are authorized.
