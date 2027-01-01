# HORECA Time — employee punch correction review contract v1

Status: implementation-ready domain contract; not an enabled API
Date: 2027-01-01
Target branch: develop
Scope: one bounded workforce feature — employee-requested correction of an existing synthetic kiosk attendance event, with manager review and immutable provenance.

## Boundary

HORECA Time remains the sole authority for actual attendance. Punches originate only from a venue-bound shared kiosk; this workflow does not add mobile punching, edit roster shifts, submit payroll, calculate penalties, or send external notifications. A correction request is a dispute/review record, not a replacement punch and not proof that the employee's requested time is correct.

All fixtures must be synthetic. Do not expose routes until authenticated identity, venue resolution, CSRF/origin protection, RBAC, transactional audit storage and focused negative tests are verified.

## Data contract

A correction request contains:
- opaque request ID, business ID, venue ID and employment-episode reference;
- one or more referenced immutable attendance-event IDs, each with the event's observed server timestamp and event type;
- employee-supplied proposed timestamp(s), expressed as an unambiguous UTC instant plus the venue IANA timezone and displayed local representation;
- a short reason code (MISSED_PUNCH, DEVICE_OUTAGE, WRONG_EVENT, OTHER) and optional bounded explanation;
- submitted-at server UTC timestamp, request idempotency key digest, and state revision;
- status, reviewer reference, decision timestamp, decision reason code and any accepted adjustment event reference.

Do not store health diagnoses, inferred intent, continuous location, biometric data or unnecessary contact information. Keep the original event immutable. A proposed correction must never overwrite or delete the original timestamp.

## State machine

`SUBMITTED -> UNDER_REVIEW -> APPROVED | REJECTED | NEEDS_INFORMATION | WITHDRAWN`

- The employee may withdraw only while SUBMITTED or NEEDS_INFORMATION; withdrawal appends an event and does not erase the request.
- An authorized venue manager may move SUBMITTED to UNDER_REVIEW, then decide. NEEDS_INFORMATION returns to UNDER_REVIEW only after an employee response is appended.
- A manager cannot approve their own correction request where the manager is also the subject.
- Approval appends a separately typed `attendance_adjustment_approved` event referencing the original event(s), request, reviewer and reason. It does not mutate the source punch. The effective attendance projection is derived from source punches plus approved adjustment events.
- Rejection leaves source punches and the effective projection unchanged. The employee receives a reasoned decision and can submit a new request referencing the same event; no repeated edits to a closed request.
- A request may be approved in part only by recording explicit per-event outcomes; never silently accept only some proposed timestamps.

## Transaction and concurrency invariants

1. Derive employee, venue and business scope from the authenticated server principal; reject client-supplied scope as authority.
2. On submission, verify that each referenced event belongs to the active employee episode and venue, and that the event has not already been superseded by an approved adjustment.
3. Enforce unique idempotency per actor/venue/operation. Replaying a submission returns the original request and creates no duplicate audit event.
4. Review uses compare-and-swap on request revision and a single transaction for decision, approved adjustment event(s), audit record and outbox event.
5. Two concurrent reviews yield at most one terminal decision. A stale reviewer receives a conflict and must reload.
6. If audit or outbox persistence fails, roll back the decision and adjustment together.
7. Approved adjustments must not create overlapping or impossible attendance sessions. Recompute the affected employee's sequence in the transaction and reject or route to NEEDS_INFORMATION if the configured validation cannot establish a valid result.
8. Preserve original kiosk event, request history, reviewer identity, server timestamps, reason codes and all revisions as append-only provenance.

## Authorization

- Employee self-service: create/read/withdraw only their own correction requests; cannot read another employee's records or manager notes.
- Venue manager with explicit attendance-review capability: read and decide requests only for the authorized venue.
- HR/payroll-sensitive capabilities are separate and are not implied by attendance-review permission.
- Offboarded or suspended identities cannot submit new requests. Historical requests and decisions remain attributable under the approved retention policy.
- Kiosk credentials cannot approve corrections. Shared kiosk sessions do not inherit manager or employee browser sessions.

## API proposal (not enabled)

- `POST /api/v1/time/me/corrections`
- `GET /api/v1/time/me/corrections?from=...&to=...`
- `POST /api/v1/time/me/corrections/{request_id}/withdraw`
- `GET /api/v1/time/manager/corrections?status=...`
- `POST /api/v1/time/manager/corrections/{request_id}/review`

Mutations require authenticated session, CSRF/origin defenses, rate limiting, idempotency, server-derived venue context and optimistic revision. The response must distinguish forbidden, stale revision, invalid transition and unavailable storage without leaking whether another employee or venue has a matching event.

## Focused acceptance tests required before implementation

1. Employee A cannot submit a correction against Employee B's event, including by guessing an opaque ID.
2. Cross-venue event references fail without revealing whether the event exists.
3. Valid request preserves the source punch byte-for-byte and appends one request/audit event.
4. Duplicate idempotency key returns the original request and does not duplicate records.
5. Concurrent manager decisions produce exactly one terminal decision and at most one approved adjustment.
6. Manager cannot approve their own request; a manager without attendance-review capability is denied.
7. Rejection leaves the effective attendance projection unchanged and records a reason.
8. Approval appends an adjustment; original event and request history remain unchanged.
9. DST overlap/gap test vectors preserve the intended UTC instant and venue-local representation; ambiguous local-only input is rejected.
10. A proposed adjustment that creates an overlapping session is rejected or held for information; it cannot silently corrupt the attendance projection.
11. Audit/outbox write failure rolls back the review and adjustment atomically.
12. Suspended/offboarded employee cannot submit; historical provenance remains readable only to authorized reviewers.
13. No mobile punch, external message, payroll export, automatic penalty, real staff data or paid dependency is introduced.

## Privacy and Belgian review notes

The Belgian Data Protection Authority says work schedules and electronic time-registration data are personal data; processing must have a defined purpose and access must be limited to what is necessary. It also emphasizes employee transparency, access/correction rights, security and retention assessment for personnel records. This supports a narrowly scoped correction process and separate employee/manager views, but does not determine the lawful basis or retention period for a specific employer.

References reviewed 2027-01-01:
- GBA/APD — Work organization: https://www.dataprotectionauthority.be/professioneel/thema-s/privacy-op-de-werkplek/gegevens-van-de-werknemers/werkorganisatie
- GBA/APD — Personnel file, access, rectification and retention: https://www.dataprotectionauthority.be/professioneel/thema-s/privacy-op-de-werkplek/gegevens-van-de-werknemers/professioneel-dossier
- Belgian FPS Employment — Information about the employment relationship and work schedules: https://werk.belgie.be/nl/themas/arbeidsreglementering/informatie-over-de-arbeidsrelatie

Before real use, validate the applicable Belgian employment rules, PC 302 collective agreements, work regulations, social-document retention duties and employee information/consultation requirements with qualified counsel or the competent social secretariat. Do not infer a universal retention period or use correction outcomes for automatic discipline or wage deductions.

## Next dependency

Implement the append-only correction request and review domain in the existing Python persistence layer, with transactional tests and synthetic fixtures. Keep it internal until authentication, CSRF/origin protection, server-derived venue isolation and role authorization are verified. No endpoint or deployment is authorized by this specification.
