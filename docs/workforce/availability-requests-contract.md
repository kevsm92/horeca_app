# Staff availability requests — domain contract (2026-12-28)

Status: design increment only. The currently reachable `develop` branch exposes a repository README describing an operational KPI slice, but no discoverable application source tree or test harness was available through the connected repository interface during this run. This document is therefore a standalone contract, not a claim that an API or persistence layer exists.

## Scope

A staff member may submit availability windows or an unavailable interval for manager consideration. This is separate from a published shift: accepting a request does not silently rewrite an existing roster. The feature supports workforce planning without collecting diagnoses, reasons for sickness, or other sensitive explanations.

## Proposed record

```text
AvailabilityRequest
  id: stable opaque identifier
  venue_id: server-resolved tenant identifier
  staff_id: server-resolved authenticated staff identity
  kind: AVAILABLE | UNAVAILABLE
  starts_at: timezone-aware instant
  ends_at: timezone-aware instant
  venue_timezone: IANA timezone used for display and calendar interpretation
  status: PENDING | APPROVED | DECLINED | WITHDRAWN
  submitted_at: server timestamp
  decided_at: server timestamp, nullable
  decided_by: manager identity, nullable
  decision_note: short non-sensitive operational note, nullable
  revision: monotonic integer
```

Intervals are half-open `[starts_at, ends_at)`; require `starts_at < ends_at`. Store instants in UTC and retain the venue IANA timezone for display. Reject naive timestamps and invalid timezone identifiers. A request spanning midnight remains one interval, not two inferred dates.

## State transitions

- Staff creates a request: no client-supplied venue or staff ownership is trusted; status starts as PENDING, revision 1.
- Staff withdraws: only own PENDING requests may become WITHDRAWN.
- Venue manager decides: only a manager authorized for the server-resolved venue may transition PENDING to APPROVED or DECLINED.
- Terminal states are immutable. A correction requires a new request linked by an audit reference; do not overwrite the historical decision.
- Every mutation checks the expected revision and increments it atomically. Stale revisions return a conflict and do not mutate state.
- Decision records capture actor and server time. Do not support backdating or batch approval.

## Authorization and privacy invariants

1. Resolve venue membership and staff identity from the authenticated server session; ignore tenant and actor IDs in request bodies.
2. Staff may read and withdraw only their own requests. Managers may read and decide requests only within venues for which they hold the explicit workforce-management grant.
3. Return a non-disclosing not-found response for cross-venue and other-staff identifiers where revealing existence would leak data.
4. Do not add a free-text reason field for absence or sickness. If a future lawful process needs absence status, store only the minimum approved category and dates in a separately permissioned HR domain.
5. Availability is a planning preference, not attendance evidence, a performance score, or proof that a worker was present.
6. Approving availability never creates, edits, or publishes a shift. Roster conflict validation remains a separate manager-controlled operation.

## Minimal acceptance tests required before implementation is exposed

- Reject missing, malformed, naive, zero-length and reversed intervals.
- Accept valid intervals crossing midnight and daylight-saving transitions when supplied as timezone-aware instants.
- Staff A cannot read or withdraw Staff B's request, including within the same venue.
- A manager from Venue B cannot list or decide Venue A requests.
- A staff identity cannot submit a request for another staff member or venue by forging body fields.
- Only PENDING requests can be decided; terminal transitions are rejected.
- Concurrent decisions using the same revision yield exactly one success; the stale writer receives a conflict.
- Audit actor, server timestamp and revision are preserved; client timestamps cannot backdate decisions.
- Approval does not modify any roster shift or imply clock-in/attendance.
- Serialized responses omit privileged HR data and any diagnosis/reason fields.

## Integration dependencies

Implement after verifying the actual Python application framework, session/authentication middleware, venue membership model, staff identity model, and transactional storage on `develop`. Reuse the established roster revision and audit conventions rather than introducing a second concurrency scheme. Keep the route private until authentication, venue isolation, manager authorization and focused negative tests pass.

No live staff records, notifications, mobile punches, payroll actions, external services or paid dependencies are part of this increment.
