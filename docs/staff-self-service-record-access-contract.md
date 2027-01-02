# Staff self-service record access contract (draft)

Status: design contract only; no employee data, HTTP route, authentication mechanism, or production workflow is implemented by this document.

## Purpose

Define the minimum safe read model for a staff member to inspect their own scheduled work and factual attendance records. This is a workforce-foundation increment; it does not authorize mobile punches (attendance remains kiosk-only), payroll processing, or manager access to privileged HR data.

## Trust boundary

- Resolve the authenticated principal from the server-validated session. Never accept a staff ID or venue ID from query parameters as authority.
- Resolve the principal's active venue membership server-side. Reject missing, disabled, or ambiguous membership.
- Resolve the staff record through the unique membership-to-staff association. A caller cannot select another staff member by changing a path or request field.
- Managers use a separate permission-gated read contract; this self-service contract must not broaden manager or HR privileges.
- Fail closed on missing identity, membership, association, or authorization. Do not fall back to demo fixtures on API failure.

## Proposed versioned read surface

`GET /api/v1/me/work-records?from=YYYY-MM-DD&to=YYYY-MM-DD`

The date range is inclusive in the venue's configured IANA timezone and bounded by server policy (recommended maximum 31 calendar days per request). Invalid dates, reversed ranges, and unsupported ranges return a validation error.

Response fields:
- `venue_timezone`: configured IANA timezone identifier.
- `range`: normalized inclusive local dates.
- `scheduled_shifts[]`: stable shift ID, local start/end, explicit UTC instants with offsets, role/station labels, and status (scheduled/cancelled/published).
- `attendance_events[]`: only the caller's own kiosk-originated factual events; event ID, event type (clock-in, clock-out, break-start, break-end), recorded UTC instant, venue-local rendering metadata, source (kiosk), and correction state.
- `correction_requests[]`: own requests only, requested change, reason supplied by employee, status, reviewer decision and timestamps. Do not silently rewrite the original event.
- `generated_at`: server UTC timestamp.

Do not include other employees, manager notes, diagnosis, medical documents, disciplinary data, wage rates, inferred punctuality scores, location tracking, device identifiers, or raw security/session data.

## Temporal and integrity rules

- Store event instants in UTC; retain the venue IANA timezone for interpretation and display.
- Preserve the original event and append a correction/review record. Never backdate by mutating the source event.
- Cross-midnight shifts are represented by distinct start and end instants; local display may show the next-day offset.
- Handle daylight-saving gaps/overlaps explicitly. Reject ambiguous local-time writes unless an offset/fold resolution is supplied by a trusted kiosk flow.
- Distinguish no recorded event from a confirmed absence of work. Missing data is not proof of lateness or misconduct.
- A schedule is not evidence that a person clocked in. Scheduled and actual attendance remain separate collections.

## Error semantics

- `401`: no valid authenticated session.
- `403`: authenticated principal lacks an active staff self-service membership.
- `404`: requested resource does not exist within the caller's authorized self scope; avoid revealing whether another staff record exists.
- `422`: invalid or excessive date range.
- `503`: source unavailable; never substitute fictional or cached data while presenting it as current.

## Minimum acceptance tests before implementation

1. Unauthenticated request is rejected.
2. Staff A cannot retrieve Staff B by altering path, query, headers, or body.
3. A membership in venue A cannot read records in venue B.
4. Disabled membership and missing staff association fail closed.
5. The response schema contains no privileged HR, health, wage, or peer data.
6. Scheduled shifts never synthesize attendance events.
7. Cross-midnight and daylight-saving boundary fixtures preserve UTC instants and correct venue-local dates.
8. Correction requests append review state and preserve original attendance evidence.
9. Invalid and oversized ranges are rejected.
10. Source failure returns unavailable, not zero or demo data.

## Implementation dependencies and gates

Before adding the route, inspect the actual Python package, persistence layer, authentication/session middleware, venue resolver, role model, migration/test conventions, and current develop head. Reuse those components rather than introducing a second framework or identity store. If any trust-boundary component is absent, keep the endpoint unexposed and implement only isolated domain logic plus negative tests. No public backend deployment until authentication, CSRF, tenant isolation, authorization, secret hygiene, and relevant tests are verified.

Use synthetic fixtures only. No external notifications, payroll exports, mobile punches, real staff records, paid services, or additional spend.
