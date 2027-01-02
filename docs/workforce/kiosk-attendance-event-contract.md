# Kiosk attendance event contract (design increment)

Status: domain contract only. This document does not claim that a kiosk, attendance API, authentication middleware, or persistence implementation exists.

## Purpose and boundary

Represent factual start/end and break events recorded at an authorized venue kiosk. Attendance is separate from the planned roster: a scheduled shift never creates a punch, and a punch never silently edits a scheduled shift. No mobile punch flow, GPS, continuous tracking, face recognition, productivity scoring, or automated disciplinary action is in scope.

Use synthetic identities and timestamps until venue authentication, role grants, retention rules, and Belgian employment/GDPR review are verified.

## Event envelope

Each accepted event is immutable and contains:

- `event_id`: server-generated UUID.
- `venue_id`: derived from the authenticated kiosk's server-side device registration, never trusted from the request body.
- `worker_id`: worker identity resolved within that venue.
- `event_type`: one of `shift_start`, `shift_end`, `break_start`, `break_end`.
- `occurred_at`: server-accepted UTC instant.
- `venue_timezone`: IANA timezone snapshot used for venue-local display and workday grouping.
- `device_id`: registered kiosk identifier.
- `recorded_at`: server receipt timestamp, distinct from `occurred_at`.
- `idempotency_key`: unique within venue + device + operation; payload hash retained to detect key reuse with changed content.
- `source`: fixed enum `venue_kiosk`; clients cannot assert another trusted source.

The kiosk may submit a local observation time only as an untrusted diagnostic field. It must not replace the server timestamp or be used to backdate a punch. Device clock drift should be surfaced for review, not silently corrected into a trusted time.

## State transition rules

A worker's event stream is validated transactionally in event-time order against the current accepted state:

| Current state | Accepted event | Next state |
|---|---|---|
| Off shift | `shift_start` | On shift, not on break |
| On shift, working | `break_start` | On break |
| On shift, on break | `break_end` | On shift, working |
| On shift, working | `shift_end` | Off shift |
| On shift, on break | `shift_end` | Off shift, with an explicit open-break anomaly requiring review |

Reject duplicate or impossible transitions without creating an accepted event. Do not silently synthesize a missing break end. An open break at shift end is recorded as an anomaly and requires an authorized correction/review workflow. A new shift start while already on shift is rejected pending resolution.

## Atomicity and retry behavior

1. Authenticate the registered kiosk and resolve its venue from server-side device enrollment.
2. Resolve the worker only inside that venue and verify the kiosk is allowed to record attendance for the venue.
3. Check idempotency key and payload hash.
4. Lock or serialize the worker's attendance stream for the transaction.
5. Validate transition against the latest accepted event/state.
6. Append the event and update any derived current-state projection atomically.
7. Commit before returning the accepted event identifier and current state.

A repeated key with the same payload returns the original result without a second event. Reuse with a different payload is rejected. A concurrent conflicting transition must not produce two accepted events; return a conflict and require a fresh read. Rejected requests do not enter the accepted event ledger.

## Corrections and provenance

Never update or delete an accepted punch to conceal an error. A correction is a separate append-only record containing the referenced event, proposed corrected instant/type, reason, requester, reviewer, decision, and server timestamps. Only a separately authorized manager/HR role may approve it; the original event remains visible in the audit history. Workers must have a transparent route to inspect their own records and request correction. No automatic wage deduction, penalty, or disciplinary conclusion follows from an anomaly.

## Minimal authorization model

- Kiosk: create attendance events only for its enrolled venue and active worker identities; no roster editing, bulk export, or cross-venue lookup.
- Worker: read own attendance and correction status only, once a verified employee identity/session exists.
- Manager: read venue attendance and review corrections only with an explicit venue-scoped grant.
- HR-privileged role: access only separately approved employment records; not implicitly granted by generic manager access.

Every query is scoped by server-derived venue and, for worker self-service, server-derived worker identity. Denials must not reveal whether a foreign-venue worker exists.

## Focused acceptance tests before implementation

1. A scheduled shift without a kiosk event remains not-present.
2. Valid start/break-start/break-end/end sequence produces four ordered immutable events.
3. Duplicate idempotent retry produces one event; same key with changed payload is rejected.
4. Two concurrent shift-start requests yield at most one accepted event.
5. Break-end without break-start and duplicate shift-start are rejected without ledger mutation.
6. A kiosk enrolled for venue A cannot record or enumerate venue B workers, even if a foreign worker ID is supplied.
7. Client-supplied venue, source, and worker ownership claims cannot override server-side resolution.
8. Shift end during an open break creates a review anomaly; it does not fabricate a break-end event.
9. Correction approval appends provenance and preserves the original event.
10. DST boundary display uses the stored UTC instant and venue IANA timezone without ambiguous local-time comparison.

## Operational and legal gates

This is an engineering contract, not legal advice or a statement of Belgian working-time compliance. Before enabling real attendance records, validate applicable Belgian working-time rules, sector collective agreements, work regulations, worker transparency/consultation duties, GDPR lawful basis, access restrictions, retention periods, and correction/dispute procedure with qualified advisers. Collect no diagnosis or unnecessary health data. Keep attendance factual and purpose-limited.

No live kiosk, real staff data, public endpoint, external notification, payroll export, or deployment is enabled by this specification.
