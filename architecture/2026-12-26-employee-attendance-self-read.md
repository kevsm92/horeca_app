# 2026-12-26 — Employee self-read of attendance records

## Increment
Adds a bounded, read-only employee projection over trusted kiosk attendance events and approved corrections. Employees can inspect original recorded timestamps and effective timestamps after a separately approved correction. Source events are never rewritten.

## Privacy and integrity
- Requires an authenticated principal with server-derived venue and staff identity.
- Filters to that exact employee and venue; never returns another employee's records.
- Includes only event ID/type, original/effective timestamps, recorded timestamp and correction approval reference.
- Omits kiosk/device identifiers, manager identity/notes, diagnosis, payroll and other HR-only fields.
- An adjustment is reflected only when its decision is explicitly approved and matches venue, request and source event. Pending/rejected/unmatched adjustments fail closed.
- Window is timezone-aware, positive and capped at 93 days; output limit is 1–500.
- Pure projection only: no HTTP route, persistence mutation, payroll calculation or disciplinary inference.

## Verification
Eight focused tests passed against the exact module and test source in an isolated Python execution. They cover own-record scope, authentication, cross-venue filtering, approved correction mapping, unapproved/mismatched correction rejection, duplicate correction rejection, time-window/limit validation, sensitive metadata omission and non-mutation.

## Integration dependency
A future employee portal route must use the authenticated session principal, venue-scoped database queries, explicit self-read authorization and CSRF/origin protection for browser-mediated access. Persistence must supply immutable source events and append-only correction decisions in one consistent snapshot. Synthetic records only; no public endpoint or deployment is introduced.
