# Staff self-service schedule and time-history read contract v1

Status: DESIGN INCREMENT — not an implemented or exposed API
Date: 2026-12-31
Branch: develop
Data: fictional fixtures only
Constraints: €0 incremental spend; no live employee data, payroll, punches, external messages, or public deployment.

## Purpose and boundary

Define the minimum employee-facing read model that can be implemented after the authenticated Python identity, venue-resolution, CSRF/origin, RBAC, and persistence foundations are verified. This is separate from the manager roster read model: an employee must never gain roster-enumeration capability merely by having self-service access.

The employee portal is read-only for published shifts and recorded work-time history. It may later submit a correction request through a separate audited workflow, but it never creates or edits attendance punches. Clock-in/out and breaks remain restricted to the approved venue-bound shared kiosk.

## Proposed read resources

- `GET /api/v1/staff/me/schedule?from=YYYY-MM-DD&to=YYYY-MM-DD`
- `GET /api/v1/staff/me/time-summary?from=YYYY-MM-DD&to=YYYY-MM-DD`

Both resources require an authenticated active staff principal and a specific effective self-service capability. The server resolves the principal's active employment episode and venue; request parameters cannot select a staff ID, employment episode, business, or venue. Missing, ambiguous, suspended, offboarded, or revoked identity context fails closed.

### Schedule response

Return only the caller's own published assignments in the requested bounded date range:

- opaque shift ID and revision;
- venue-local start/end representation, IANA timezone, and unambiguous UTC instants;
- role and station labels needed to understand the assignment;
- publication state and last server update timestamp;
- explicit status for cancelled or superseded shifts, if retained in the requested history window.

Do not return colleague names, contact details, availability, absence, leave reasons, manager notes, wage rates, payroll data, or other HR-sensitive fields. Draft/unpublished roster content is excluded. Cross-midnight shifts are represented by their actual start and end instants rather than truncated to a calendar day.

### Time-history response

Return only the caller's own authoritative kiosk attendance events and approved corrections, with source and provenance:

- event type (clock-in, break-start, break-end, clock-out, approved correction);
- server-recorded UTC timestamp and venue-local rendering metadata;
- event status and correction linkage;
- freshness/source status for any derived summary.

Never infer attendance from a scheduled shift. Do not silently fill missing punches, convert unavailable history to zero hours, or present an unapproved correction as authoritative. Raw events remain append-only; corrections are separate, manager-reviewed records.

## Date and timezone handling

- Require a bounded query range and validate the venue's IANA timezone from trusted venue configuration.
- Preserve UTC instants and render local wall time with an explicit timezone identifier/offset.
- If a future mutation accepts a local wall time, reject nonexistent DST-gap times and require explicit disambiguation for repeated DST-overlap times. Do not guess.
- A shift ending on the following local date remains one shift with a single stable ID and revision.

## Authorization and privacy invariants

1. Actor identity and venue are derived from the authenticated server principal, never query/body fields.
2. Enforce active employment episode, venue membership, exact capability and effective grant interval on every request.
3. Employee A cannot retrieve Employee B's schedule or time history, even if a guessed ID is supplied; these endpoints do not accept employee IDs at all.
4. An offboarded or suspended identity loses access immediately; historical records remain available only to separately authorized retention/audit roles.
5. Manager access remains a distinct capability and separate response contract. Self-service permission does not imply roster or HR access.
6. Apply bounded pagination/range limits, no-store/private response caching, conservative rate limits, and access audit events without copying unnecessary personal data into logs.
7. Browser mutations in any later correction flow require CSRF/origin protection and idempotency; these read endpoints must not mutate state.
8. No employee scoring, productivity inference, camera-derived monitoring, diagnosis, or payroll calculation is included.

## Focused acceptance tests required before route exposure

- Active employee sees only their own published shifts and own time events.
- Supplying a different employee, venue, or employment-episode identifier is impossible or rejected without existence disclosure.
- Suspended/offboarded identity and expired/revoked self-service grant are denied.
- Manager-only fields and unpublished roster changes are absent from employee payloads.
- Scheduled shift without a kiosk punch remains scheduled, not present; absent source data is unavailable, not zero.
- Cross-midnight shifts preserve exact UTC instants and venue-local dates.
- DST gap/overlap fixtures round-trip only with explicit policy and never silently shift an instant.
- Approved corrections are visibly distinct from raw punches; pending requests do not rewrite history.
- Repeated GETs are side-effect-free and cannot create attendance or correction records.
- Responses and logs contain no colleague details, health diagnosis, contact data, wages, or secrets.

## Implementation gate and dependencies

No route should be exposed until the repository has a verified Python HTTP application, authenticated principal/session, server-derived venue context, CSRF/origin defenses for browser mutations, trusted persistence, capability checks, and negative tenant-isolation tests. At the inspected develop state, the staff modules are pure Python domain/policy code and the role/Time architecture document explicitly remains a design backlog; no verified HTTP/auth implementation or runnable test harness was found in the inspected paths. This file therefore specifies the next bounded implementation contract and does not claim endpoint or test completion.

Next implementation order: (1) establish/verify the Python test harness and authenticated principal boundary; (2) implement the pure employee projection with synthetic fixtures and unit tests; (3) add authenticated read routes only after the security gate; (4) add a separate audited correction-request workflow without mobile punches.

## Belgian working-time research guardrail

The Belgian FPS Employment describes an 11-hour daily rest principle and a break requirement when work exceeds six hours, while the duration and detailed conditions for breaks depend on applicable collective agreements or royal decrees; exceptions and sector-specific rules exist. Do not hardcode a universal roster validator. Validate the applicable joint committee, collective agreement, work regulations, contract and lawful derogations for each venue before any automated warning or blocking rule is enabled.

Official references reviewed 2026-12-31:
- https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/rusttijden
- https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/arbeidsduur-en-vermindering-van-arbeidsduur

These are product-design inputs, not legal advice or a determination for an individual employer.
