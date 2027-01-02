# Staff availability requests — bounded domain increment

**Date:** 2026-12-22  
**Status:** architecture contract; implementation not yet verified  
**Scope:** employee-submitted recurring or date-bounded availability preferences. This is not a shift swap, leave request, absence record, or schedule publication.

## Domain boundary

An availability request expresses when a worker says they are or are not available to be scheduled. It does not create, change, or cancel a shift. A manager must review it before it influences a roster. A published roster remains authoritative until a separate, authorized roster revision is published.

Each request is venue-scoped and belongs to one staff identity in that venue. Resolve the venue and actor from the authenticated server-side principal; never accept either as authoritative from request JSON. Do not expose another worker's request to an employee.

## Minimal record

- `id`: opaque stable identifier
- `venue_id`, `staff_id`: server-derived ownership references
- `kind`: `available` or `unavailable`
- `effective_from`, `effective_until`: local calendar dates, inclusive; bounded and validated
- `weekday`: optional ISO weekday for a recurring preference
- `local_start`, `local_end`: optional local wall-clock interval; both present or both absent
- `timezone`: IANA venue timezone captured at submission
- `note`: optional short, non-sensitive operational note; explicitly reject medical details and do not request reasons
- `status`: `pending`, `accepted`, `declined`, `withdrawn`
- `created_at`, `updated_at`: server-generated UTC instants
- `revision`: monotonically increasing integer for optimistic concurrency

Avoid storing diagnosis, protected characteristics, inferred preferences, or free-form health information. Retain only for a documented scheduling purpose and approved retention period.

## State transitions

1. Staff may create a pending request and edit/withdraw their own pending request.
2. A manager with venue-scoped roster-management permission may accept or decline a pending request.
3. Decision requires the expected revision. A stale revision returns a conflict and leaves the record unchanged.
4. Accepted/declined decisions are terminal for that request; a changed preference requires a new request.
5. Every transition appends an audit event with actor, venue, timestamp, prior/new state, and revision. No backdating or silent overwrite.

A manager decision is a scheduling input, not a guarantee of hours or an automatic change to an already published shift. The roster editor must separately resolve overlaps, rest constraints and coverage, then publish through its existing revision-controlled workflow.

## Validation and time semantics

- Require `effective_from <= effective_until`; cap the date span and recurring horizon in configuration.
- Require valid IANA timezone and valid local times. For overnight intervals, require an explicit next-day interpretation; do not infer from end-before-start.
- Reject zero-length intervals and ambiguous/nonexistent local times at daylight-saving transitions unless the client supplies an explicit disambiguation policy supported by the domain.
- Normalize instants to UTC for audit while retaining local dates/times and timezone for the worker's intent.
- Do not silently convert an availability preference into a clock-in, absence, leave entitlement, or attendance event.

## Authorization and privacy

- Employee: create/read/update/withdraw own pending requests only.
- Manager: read and decide requests for the resolved venue only.
- Cross-venue identifiers supplied by clients must not broaden access.
- Do not add mobile punch capabilities; attendance remains kiosk-only.
- No automatic penalties, ranking, employee scoring, or adverse action from a request or its absence.
- Provide an employee-visible decision and correction route; preserve the audit trail.

## Minimal acceptance tests before implementation is considered complete

1. Employee A can create and read own request; cannot read or mutate employee B's request.
2. A manager in venue A cannot read or decide a request in venue B, even with its identifier.
3. A non-manager cannot decide a request.
4. A stale revision cannot overwrite a concurrent decision; exactly one decision succeeds.
5. Terminal requests cannot be edited or decided again; withdrawal is limited to pending requests.
6. Invalid date ranges, missing interval endpoints, invalid timezone, and ambiguous DST intervals are rejected.
7. UTC audit timestamps are server-generated; client-supplied timestamps and venue/staff IDs are ignored.
8. Accepting a request does not mutate any shift or published roster snapshot.
9. Notes are bounded and sensitive/medical content is not solicited; no health fields exist in the schema.

## Dependencies / release gate

Implement only after inspecting the current staff identity, authorization, audit, and roster revision models on `develop`. Reuse their transaction and conflict conventions rather than introducing a parallel identity or audit system. Add focused Python tests and venue-isolation tests in the same change. Do not expose an HTTP route until session authentication, CSRF/origin protection, RBAC, server-derived venue resolution, and secret hygiene are verified. Synthetic staff only; no external notifications, payroll actions, deployment, or spend.

**Current limitation:** this document is a design increment only. No application source was modified and no tests were run because the current source tree could not be enumerated or fetched in this execution environment.
