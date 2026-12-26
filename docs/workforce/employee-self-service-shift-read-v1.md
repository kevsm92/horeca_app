# Employee self-service: own-shift read boundary (v1)

Status: architecture increment; not an implemented or enabled endpoint.
Date: 2026-12-22
Data policy: synthetic fixtures only; €0; no external integrations.

## Scope

Define the minimum read model for an authenticated employee to view their own published shifts. This is separate from manager roster administration and clock-in/out. It does not create mobile punches (the approved timekeeping boundary remains kiosk-only).

## Trust boundary

- Resolve the authenticated principal from the server-validated session; never accept an employee ID or venue ID as authority from query, path, body, or client storage.
- Resolve employee-to-venue membership server-side and require active membership for the venue context.
- Derive the employee record from that membership. The employee may read only their own records.
- Return only published shifts assigned to that employee. Draft/unpublished roster content and other employees' assignments are excluded.
- Reject missing, expired, revoked, or malformed sessions before accessing shift data.
- Use parameterized queries and a venue-scoped predicate in the same query; do not fetch globally and filter in application memory.

## Proposed versioned contract

GET /api/v1/me/shifts?from=YYYY-MM-DD&to=YYYY-MM-DD

Response fields per shift:
- shift_id: opaque stable identifier
- starts_at, ends_at: RFC 3339 timestamps with explicit offset
- venue_timezone: IANA timezone identifier used for roster interpretation
- station_name: optional, non-sensitive station label
- publication_revision: integer revision of the published roster snapshot

The response must not include wage rates, absence reasons, HR notes, manager comments, other employees, or internal audit metadata. No clock status should be inferred from scheduled shift data.

## Validation rules

- Bound the date window (recommended maximum 31 calendar days); reject reversed or malformed ranges.
- Interpret calendar boundaries in the venue's configured IANA timezone; serialize instants with offsets.
- Return an empty list for a valid range with no published shifts.
- Do not expose draft shifts, even if the caller knows a shift identifier.
- Treat stale or inactive membership as unauthorized; do not silently fall back to another venue.
- Avoid distinguishing whether a foreign employee or shift identifier exists.

## Required focused tests before implementation is exposed

1. Employee A can read only A's published shifts.
2. Employee A cannot read Employee B's shifts by changing IDs or venue parameters.
3. A user with membership in Venue A cannot cross-read Venue B.
4. Revoked session and inactive membership are denied.
5. Draft shifts are never returned.
6. Empty valid range returns an empty collection.
7. Invalid, reversed, and overlong date ranges are rejected.
8. Timestamps preserve explicit offsets and venue timezone context.
9. Response schema contains no pay, absence diagnosis, HR note, or other-worker fields.

## Implementation dependencies / blockers

The verified source reachable in this run contains only the initialization README; no Python application, authentication/session implementation, employee membership model, roster schema, or test harness was recoverable from remote develop. This contract is not executable yet and must not be represented as an API or security control already in force.

Next dependency: recover or implement Python persistence and authenticated session/membership foundation, then implement this contract with server-derived identity and the tests above. Keep the route private until those gates pass.