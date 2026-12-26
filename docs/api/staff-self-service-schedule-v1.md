# Staff self-service read contract v1

Status: proposed contract; not an implemented or exposed API.
Date: 2026-12-22
Target: `develop`
Scope: one read-only, employee-owned schedule summary. No punches, corrections, HR records, or manager roster access.

## Proposed resource

`GET /api/v1/staff/me/schedule?from=YYYY-MM-DD&to=YYYY-MM-DD`

The authenticated principal is the only source of employee identity and venue membership. The request MUST NOT accept `employee_id`, `staff_id`, `venue_id`, role, or capability selectors. Resolve the active employment episode and venue server-side; reject missing or ambiguous context.

A successful response is scoped to one authorized venue and one employee:
- `schema_version`: `1`
- `venue_timezone`: IANA timezone from trusted venue configuration
- `range`: inclusive local calendar dates actually queried
- `generated_at`: server UTC timestamp
- `shifts[]`: opaque shift ID, local date, start/end instants in RFC 3339 UTC, venue-local start/end labels, station label where permitted, and schedule state (`PUBLISHED`, `CANCELLED`)
- `source_status`: `CURRENT` or `STALE`, with source revision and last successful refresh timestamp when known

Do not return other employees, contact details, pay rates, absence reasons, manager notes, HR attributes, kiosk secrets, raw attendance events, or internal audit payloads. Actual attendance is a separate HORECA Time authority and MUST NOT be inferred from scheduled shifts. If actual time is later shown, it needs a separate capability and explicit freshness/status fields.

## Range and time rules

- Require valid ISO calendar dates, `from <= to`, and a bounded range (maximum 31 local dates).
- Interpret dates in the venue's configured IANA timezone; store and compare shift instants in UTC.
- Include a shift when its occupied interval intersects the requested local-date window, so cross-midnight shifts are not truncated.
- Return both UTC instants and venue-local display labels with explicit offset where ambiguity exists (DST transitions).
- Never fabricate missing shifts as days off. An empty `shifts` array means no published shifts in a successfully queried range; unavailable/stale source state remains explicit.

## Authorization and privacy gates

1. Require an authenticated, active staff principal and active employment episode.
2. Resolve venue membership and employee reference from server-side identity mapping.
3. Enforce self-only scope in the query predicate, not by filtering a broad result in the client.
4. Default deny; suspended/offboarded identities and revoked grants fail closed.
5. Apply session revocation and CSRF/origin protection to the broader browser application before exposing this route; although GET is read-only, it still requires authentication and authorization.
6. Rate-limit and avoid caching across principals. Any private cache key must include principal, venue, range and source revision; safest initial behavior is no shared cache.
7. Log access minimally (actor reference, venue, action, timestamp, outcome); do not log response bodies or unnecessary personal data.

## Response-state semantics

- `200`: authorized query completed; empty is valid and distinct from unavailable.
- `401`: no valid authenticated session.
- `403`: authenticated principal lacks active self-service access; do not reveal another employee's existence.
- `400`: invalid or overlong date range.
- `503`: schedule source unavailable; do not return an empty array as a substitute.
- A stale projection may return `200` only with `source_status: STALE` and its last successful refresh timestamp; it must never be labelled live/current.

## Focused acceptance tests required before implementation

- Principal A cannot request or receive principal B's shifts, including by adding guessed identity/venue query parameters.
- Cross-venue and inactive employment episodes fail closed.
- Suspended/offboarded principals cannot read schedule history through this endpoint.
- Published empty range returns empty; unavailable source returns 503; stale source is explicitly marked.
- Cross-midnight and DST-boundary shifts intersect the correct local date range without changing UTC instants.
- Overlong, reversed, malformed and impossible dates are rejected.
- Response schema excludes pay, absence details, contact data, manager notes and other staff.
- Shared cache cannot serve one employee's response to another.

## Implementation gate and dependencies

This contract is not permission to expose a route. First verify the actual Python persistence and authentication stack, venue resolution, CSRF/origin controls, revocation behavior, and RBAC. Implement the query in the existing Python domain/storage layer, add the tests above, and only then wire an authenticated HTTP handler. Keep all fixtures fictional; no employee communications, mobile punches, payroll output, or deployment are part of this slice.
