# Staff self-service: own schedule and time-history read contract v1

Status: proposed implementation contract; not an enabled API
Date: 2026-12-18
Target branch: develop
Scope: one read-only employee self-service slice
Data: fictional fixtures only

## Purpose

Define the smallest useful staff-portal read model for an authenticated worker to inspect their own upcoming/past shifts and recorded attendance/break history. This complements the approved role-specific workspace and separate HORECA Time boundary. It does not create punch, correction, payroll or manager endpoints.

## Trust boundaries

- The authenticated principal is resolved by the server. The request contains no employee ID or venue ID selector.
- Resolve the active staff identity and venue membership from that principal. Require an active, effective self-service capability; default deny.
- Query only records whose staff identity equals the server-resolved identity and whose venue equals the server-resolved venue. Do not rely on filtering in React.
- Reject suspended/offboarded identities and ambiguous venue membership. Do not return manager notes, other workers, HR-sensitive fields, diagnosis, wage/rate data or raw kiosk credentials.
- HORECA scheduling remains authoritative for planned shifts. HORECA Time remains authoritative for actual attendance and break events. A scheduled shift is never evidence of presence.
- A missing Time projection is `unavailable`, not zero hours or no break. Include source freshness so a stale projection cannot be mistaken for live data.

## Read contract

Illustrative versioned route: `GET /api/v1/staff/me/work-summary?from=YYYY-MM-DD&to=YYYY-MM-DD`.

The server validates a bounded date window and uses the venue's configured IANA timezone for calendar grouping. Response sections are independently nullable:

- `schedule`: source status (`available|empty|unavailable|stale`), source revision/as-of timestamp, and the caller's shifts only; each shift has opaque ID, local start/end with timezone/offset, role/station labels permitted for self-service, and status (`scheduled|cancelled|published`). Cross-midnight shifts retain unambiguous instants and local display values.
- `attendance`: source status and freshness, plus caller's own append-only clock-in/out events and break-start/end events. Each event includes opaque ID, event type, server-recorded instant, venue-local display value and correction provenance reference where applicable. Do not overwrite or hide the original event when a reviewed correction exists.
- `correction_summary`: only the caller's own requests, with opaque ID, submitted timestamp, status (`pending|approved|rejected|withdrawn`) and decision timestamp/reason category when permitted. No manager-only commentary.

No totals are computed across unavailable or stale intervals. If duration summaries are later added, derive them from trusted event pairs, explicitly mark incomplete sessions, and distinguish original records from approved adjustments.

## Failure semantics

- 401: no valid authenticated session.
- 403: identity inactive, capability absent, or venue membership invalid.
- 400: malformed or out-of-policy date range.
- 503: authoritative source unavailable; return no fabricated fallback.
- 200 with explicit section status: valid request where a source is empty, stale or independently unavailable.

Avoid returning 404 for another employee's record in a way that permits identity enumeration; this route never accepts another employee's identifier.

## Minimal acceptance tests before implementation exposure

1. Authenticated synthetic employee sees only their own shifts, punches, breaks and correction summaries.
2. Altering query parameters cannot select another employee or venue.
3. Two synthetic venues with overlapping opaque IDs remain isolated.
4. Suspended/offboarded identity and revoked capability are denied.
5. A scheduled shift with no clock-in remains scheduled and is not shown as present.
6. Missing/stale Time data is explicitly unavailable/stale and never serialized as zero or a successful no-break result.
7. A correction adds provenance without rewriting the original event; pending/rejected corrections do not alter recorded time.
8. Date boundaries around midnight and daylight-saving transitions preserve correct instants and venue-local labels.
9. Response excludes other staff, HR/health fields, pay rates, PINs, device secrets and manager-only notes.
10. No write method or mobile punch action is exposed by this slice.

## Explicit non-goals and release gates

No clock-in/out, break punch, correction submission, payroll calculation/export, attendance approval, external notification or public deployment. The kiosk-only rule remains unchanged. Before route exposure, the existing application must demonstrate authenticated session handling, CSRF/origin protection for any future writes, server-derived venue resolution, RBAC, revocation behavior, secret hygiene and the negative tests above. Belgian employment/GDPR review and retention decisions remain prerequisites before real employee data.

## Next dependency

Inspect and verify the actual Python application, staff identity/role implementation and HORECA Time storage. Implement this read model only after confirming the authenticated principal and authoritative data adapters; do not create a parallel identity store or pretend the contract itself is a working endpoint.
