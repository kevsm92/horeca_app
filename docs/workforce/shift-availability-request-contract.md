# Shift availability request contract (synthetic-data milestone)

**Status:** architecture increment; not an implemented API or legal determination.
**Scope:** employee-submitted availability windows for roster planning. This does not publish or alter a roster, create a shift swap, record attendance, or process absence/health information.

## Aggregate

An availability request is venue-scoped and belongs to one staff identity:
- `id`: opaque stable identifier
- `venue_id`, `staff_id`: resolved from the authenticated session on write; never accepted as authority from client input
- `starts_at`, `ends_at`: RFC 3339 timestamps with explicit offset; require start < end
- `preference`: `available` or `unavailable`
- `status`: `submitted`, `accepted`, `declined`, `withdrawn`
- `created_at`, `updated_at`, `revision`
- decision provenance: manager actor, timestamp and optional neutral reason code; no free-text medical details

Availability is a planning preference, not proof of working time, a contract amendment, leave approval, or a guarantee of a shift.

## State transitions

- Staff may submit a new request and withdraw their own pending request.
- An authorized venue roster manager may accept or decline a pending request.
- Terminal decisions cannot be overwritten. A correction is a new, linked decision event, preserving prior provenance.
- Requests in another venue, requests owned by another employee, and stale revisions are rejected.
- No batch acceptance and no silent conversion of declined/withdrawn requests.

## API boundary (proposed; not exposed)

- `POST /api/v1/me/availability-requests`
- `GET /api/v1/me/availability-requests?from=...&to=...`
- `POST /api/v1/manager/availability-requests/{id}/decision`

All routes require an authenticated session. Staff identity and venue are derived server-side. Manager decisions require an explicit venue-scoped roster-management permission. Apply CSRF protection to cookie-authenticated mutations, bounded date ranges, input validation, and optimistic revision checks. Do not expose this contract publicly until the existing Python HTTP/authentication middleware and route tests have been inspected and verified.

## Validation invariants

1. Timestamp values must be timezone-aware; reject naive timestamps and invalid intervals.
2. A request can only be read or changed by its owner or an authorized manager in the same venue.
3. Decision writes must include the expected revision and be atomic; stale writes return conflict without changing state.
4. Requests do not themselves create, edit, publish, or delete shifts.
5. No sickness diagnosis, inferred health status, employee score, location tracking, or disciplinary action is represented.
6. Audit events record actor, action, entity, venue, timestamp and revision, while avoiding unnecessary personal data.

## Focused test cases required before implementation

- Valid offset-aware interval accepted; naive, malformed and reversed intervals rejected.
- Staff A cannot read, withdraw or decide Staff B's request.
- A manager from Venue B cannot read or decide a Venue A request.
- Non-manager cannot decide; unauthenticated and CSRF-invalid mutations fail closed.
- Two concurrent decisions using the same revision: exactly one succeeds; the other receives a conflict.
- Withdrawn/decided requests cannot be silently re-opened or batch-mutated.
- A request does not change any shift, punch, break or payroll record.

## Privacy and Belgian employment review gate

Collect only availability intervals needed for scheduling. Give staff transparent access to their own records and a correction route. Define a purpose-specific retention period before deployment; do not assume one universal personnel-file retention period. Confirm applicable Belgian horeca sector rules, work regulations, collective agreements and employee-information requirements with qualified counsel/social-secretariat advice before operational use. This design is not legal advice and does not authorize monitoring or automated employment decisions.

The Belgian Data Protection Authority explains that work schedules and attendance-related records are personal data subject to GDPR, and that access to personnel files should be limited to authorized persons and purpose. See:
- https://www.dataprotectionauthority.be/professioneel/thema-s/privacy-op-de-werkplek/gegevens-van-de-werknemers/werkorganisatie
- https://www.dataprotectionauthority.be/professioneel/thema-s/privacy-op-de-werkplek/gegevens-van-de-werknemers/professioneel-dossier

## Dependencies / next increments

1. Verify and recover the actual Python workforce persistence and authentication/RBAC code from `develop`.
2. Implement the venue-scoped SQLite request table and transactional state transitions.
3. Add the focused tests above before adding employee or manager HTTP routes.
4. Integrate with roster conflict checks without treating availability as a published shift.
