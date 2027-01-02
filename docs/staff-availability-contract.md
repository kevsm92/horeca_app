# Staff availability request contract (design increment)

Status: design-only; no HTTP route or persistence is implied by this document.
Scope: venue-scoped staff availability input for the weekly roster. This is not a shift, punch, absence record, or approval of leave.

## Record

A request contains:
- `id`: stable opaque identifier;
- `venue_id`: server-derived venue scope (never trusted from a client payload);
- `staff_id`: staff identity within that venue;
- `kind`: `available` or `unavailable`;
- `starts_at`, `ends_at`: timezone-aware instants, with end strictly after start;
- `venue_timezone`: IANA timezone used to render the request in the roster;
- `status`: `pending`, `accepted`, or `declined`;
- `revision`: monotonically increasing integer for optimistic concurrency;
- `created_at`, `updated_at`: server-generated timezone-aware audit timestamps.

Do not collect a reason, diagnosis, free-text explanation, or supporting health document in this scheduling record. If a separate legally required leave process exists, keep it in a separately authorized HR domain.

## Rules

1. Resolve the authenticated actor and venue membership on the server. An employee may create, read, or withdraw their own pending requests; a roster manager may read requests for their venue and decide pending requests. A decision must record the manager actor and decision timestamp in an append-only audit event.
2. Reject naive timestamps, empty/reversed intervals, unknown staff, cross-venue staff references, invalid status transitions, and stale expected revisions. Never silently overwrite a concurrent decision.
3. Store instants, not ambiguous local wall-clock strings. Render in the venue's IANA timezone. A daylight-saving transition may make a local time ambiguous or nonexistent; the input boundary must require an explicit offset/fold resolution rather than guessing.
4. Availability expresses a preference/constraint for scheduling. It does not create a shift, prove attendance, clock an employee in, or automatically approve statutory leave.
5. Accepted unavailability should be visible to authorized roster planning. It must not automatically cancel an already published shift; that requires an explicit manager workflow and an employee-visible audit trail.
6. Do not rank, score, discipline, or penalize staff based on availability requests or response patterns. Provide a correction/appeal path for inaccurate records and a documented retention policy before production use.

## Minimum implementation tests before enabling

- employee A cannot read or mutate employee B's private request;
- venue A manager cannot access venue B staff or requests;
- a manager decision with an old revision conflicts and leaves the original decision unchanged;
- overlapping and cross-midnight intervals preserve their exact instants;
- DST ambiguous/nonexistent local inputs are rejected unless explicitly disambiguated;
- accepted unavailability does not mutate published shifts or attendance records;
- all audit timestamps are server-generated and timezone-aware.

## Dependencies / release gate

This contract depends on the venue-scoped staff identity and manager-authorized roster domain. Implement persistence and authenticated Python service methods before exposing an endpoint. Do not wire a React client to an unimplemented route. Keep fictional staff fixtures only. No mobile punch capability, external notifications, payroll data, or production deployment is authorized by this increment.
