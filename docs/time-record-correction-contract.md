# Time-record correction requests — bounded workforce feature contract

Status: design-only increment; no route, persistence, payroll export, or punch capability is enabled by this document. Synthetic records only.
Scope: an employee can challenge an inaccurate kiosk-recorded work-time or break event. The request is a review workflow; it does not edit the source event or automatically change pay.

## Domain model

### Source event
A source event is an immutable, venue-scoped event created by an approved kiosk workflow:
- `id`: opaque server-generated event ID;
- `venue_id`: trusted venue scope;
- `staff_id`: staff identity in that venue;
- `event_type`: `CLOCK_IN`, `CLOCK_OUT`, `BREAK_START`, or `BREAK_END`;
- `occurred_at`: server-recorded UTC instant;
- `venue_timezone`: IANA timezone snapshot used for display;
- `source`: kiosk/device identifier from trusted device registration;
- `sequence`: monotonic per staff/venue event sequence;
- `created_at`: server-generated audit instant.

The source event is append-only. A correction must never rewrite or delete it.

### Correction request
- `id`: opaque server-generated request ID;
- `venue_id`, `staff_id`: derived from the source event and authenticated principal, never trusted from client input;
- `source_event_id`: immutable event being challenged;
- `requested_occurred_at`: proposed UTC instant, with explicit timezone/offset resolution at input;
- `employee_note_code`: optional bounded enum such as `MISSED_KIOSK_ACTION`, `DEVICE_ERROR`, `WRONG_EVENT`, or `OTHER`; no free-text health or sensitive narrative;
- `status`: `PENDING`, `APPROVED`, `REJECTED`, or `WITHDRAWN`;
- `revision`: monotonically increasing optimistic-concurrency token;
- `submitted_at`, `decided_at`: server-generated UTC instants;
- `decided_by`: authenticated manager principal, present only after a decision;
- `decision_code`: bounded reason code; any explanatory text must be operationally necessary and access-controlled.

A decision produces a separate immutable adjustment event referencing both the original event and request. It records the accepted effective instant, approver, decision timestamp, reason code, and source revision. The original source event remains visible in audit history.

## State transitions

- Employee: create a request against an event belonging to their own staff identity; read their own requests and source/adjustment history; withdraw only a pending request.
- Authorized venue manager: read pending requests for their venue; approve or reject with an explicit decision code and expected revision.
- No transition from approved/rejected back to pending. A later challenge is a new request referencing the current effective record and prior adjustment chain.
- Duplicate submissions for the same source event and same pending proposal return the existing request or a deterministic conflict; they must not create duplicate adjustments.
- Stale revisions return a conflict and leave all records unchanged.

## Authorization and privacy

1. Resolve principal, venue membership, staff identity, and permissions on the server. Ignore or reject client-supplied `venue_id`, `staff_id`, approver, timestamps, and source-device identity.
2. Employees can view only their own time records and correction history. A manager needs an explicit venue-scoped `time_records.review` grant. HR-sensitive absence data is outside this domain.
3. Do not collect diagnoses, sickness details, biometric data, location trails, continuous monitoring data, or unnecessary attachments.
4. Keep source events, requests, decisions, and adjustments append-only. Corrections add provenance; they do not erase history.
5. The employee must be able to see the request status, decision code, original event, and resulting adjustment, and submit a further challenge through a new request.
6. No automated penalties, negative wage adjustments, disciplinary inference, or employee scoring. Payroll exports and wage calculations remain separate, disabled, and subject to legal review.
7. Apply a documented purpose-specific retention policy and access logging before production use. Provide employee-facing notice of the data, purpose, recipients, and retention criteria.

## Suggested Python service boundary

- `submit_time_correction(principal, source_event_id, proposed_instant, note_code, idempotency_key)`
- `list_my_time_records(principal, date_range)`
- `list_my_correction_requests(principal, date_range)`
- `review_time_correction(manager_principal, request_id, expected_revision, decision, decision_code)`
- `withdraw_time_correction(principal, request_id, expected_revision)`

The service must load the source event and establish its venue/staff scope before authorizing a request. Approval must atomically compare the expected revision, transition the request, and append exactly one adjustment. Use a database transaction and uniqueness constraint/idempotency record so concurrent approvals cannot produce two adjustments.

## Minimum focused tests before implementation is enabled

- employee A cannot read, submit against, withdraw, or infer employee B's events;
- venue A manager cannot read or decide venue B requests;
- a client-supplied venue, staff, approver, device, or audit timestamp cannot override trusted values;
- source events remain byte-for-byte unchanged after approval;
- concurrent approval attempts with the same revision yield exactly one adjustment;
- repeated idempotency keys do not create duplicate requests or adjustments;
- stale revisions, invalid state transitions, and unknown event IDs fail without partial writes;
- naive, nonexistent, or ambiguous local timestamps are rejected unless explicitly disambiguated; stored instants remain exact across DST changes;
- employee can read the original event, request, decision, and adjustment provenance;
- no correction changes wage/payroll output or creates an automatic penalty.

## Dependencies and release gate

Depends on verified kiosk event persistence, venue-scoped staff identity, authenticated employee self-service, manager RBAC, transactional storage, and a documented retention/employee-notice policy. Implement the Python domain/service and tests before adding HTTP routes or React controls. Keep the existing mobile-punch prohibition: this contract only allows a request to correct a previously recorded event. Do not use production employee records, send notifications, activate payroll integrations, or deploy a public API under this increment.
