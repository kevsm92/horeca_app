# Workforce foundation: append-only punch event contract

Status: design contract only; no HTTP route or database migration is implemented by this document.
Date: 2026-12-11

## Scope

Define the smallest trustworthy attendance primitive for the venue-scoped roster. Attendance is based on explicit kiosk events, never inferred from a scheduled shift. This contract does not authorize mobile punching, employee location tracking, payroll submission, or disciplinary automation.

## Event model

A punch is an immutable event with:

- `event_id`: server-generated UUID, unique across the application.
- `venue_id`: derived from the authenticated kiosk session on the server; never accepted as an authority-bearing client field.
- `staff_id`: staff member selected/verified by the venue's approved kiosk workflow and checked against the same venue.
- `kind`: `clock_in` or `clock_out`.
- `occurred_at`: server-recorded UTC instant in RFC 3339 form.
- `venue_timezone`: IANA timezone identifier captured from venue configuration (for example, `Europe/Brussels`).
- `local_work_date`: derived by the server from `occurred_at` and the captured venue timezone.
- `recorded_at`: server insertion timestamp.
- `source`: fixed enum identifying the authorized kiosk, not a free-form device claim.
- `idempotency_key`: unique within venue and source; retries return the original result.
- `actor_id`: authenticated kiosk principal; do not record unnecessary device/user metadata.

Do not accept a client-supplied timestamp as the authoritative event time. If an offline kiosk mode is introduced later, it requires a separately reviewed signed-device clock and reconciliation protocol; it is not covered here.

## State projection and invariants

The event log is authoritative; current attendance is a derived projection.

1. A staff identity and kiosk principal must both resolve to the same server-derived venue.
2. A clock-in is accepted only when the projected state is not already clocked in.
3. A clock-out is accepted only when the projected state is clocked in.
4. A duplicate idempotency key with the same request returns the original event; reuse with a different payload is a conflict.
5. Concurrent requests serialize per staff member (transaction/unique constraint), preventing two accepted clock-ins or invalid duplicate transitions.
6. Events are never edited or deleted to correct a mistake. A correction is a separate, attributable event referencing the original, with reason and manager approval; the original remains visible.
7. A scheduled shift alone never changes attendance status. Dashboard states must distinguish `scheduled`, `clocked_in`, `clocked_out`, and `attendance_unknown`.

## API boundary (future authenticated implementation)

- `POST /api/v1/kiosk/punches`: authenticated kiosk-only write; server resolves venue and kiosk permissions.
- Request contains staff reference, event kind and idempotency key only.
- Response returns event ID, accepted state, server timestamp and resulting attendance projection.
- No endpoint accepts arbitrary venue IDs, historical timestamps, role grants, or manager approval claims from the browser.
- Manager corrections use a separate manager-authorized command and append a correction record; kiosk credentials cannot invoke it.

All routes remain private until session authentication, CSRF/origin protection, role authorization, venue isolation and negative tests are verified.

## Minimum tests before implementation is considered usable

- Cross-venue staff reference rejected without disclosing whether the staff ID exists elsewhere.
- Unauthenticated and non-kiosk principals rejected.
- Duplicate key replay is idempotent; conflicting payload reuse rejected.
- Concurrent clock-in attempts yield exactly one accepted transition.
- Clock-out without clock-in rejected; repeated clock-out rejected.
- DST spring-forward and fall-back instants preserve the UTC instant and derive the correct local work date.
- Correction requires manager authorization, reason and reference; original event remains unchanged.
- Scheduled-only staff remain `attendance_unknown`, not present.
- Logs and responses exclude health, payroll and unnecessary personal data.

## Privacy and operational limits

Use synthetic staff records in development. Keep attendance visible only to the employee and authorized venue managers/HR according to least privilege. Publish the correction and appeal process to employees before real use. Retention periods, Belgian working-time rules and applicable horeca collective agreements require venue/legal review before production activation. Do not infer lateness penalties, wage deductions, productivity scores or employee behaviour from these events.

## Dependencies and next increment

Implementation requires inspection/recovery of the current Python package layout and existing roster/attendance domain, followed by a transactional SQLite event table and focused tests. The repository README currently describes the KPI slice as framework-neutral and explicitly release-gated for authentication, RBAC, venue resolution and live adapters; this document therefore adds no public route and does not relax those gates.
