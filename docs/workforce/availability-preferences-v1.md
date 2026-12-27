# Workforce availability preferences — v1 domain contract

**Status:** design increment; not an enabled staff-facing endpoint.  
**Date:** 2026-12-27  
**Scope:** employee-submitted recurring availability preferences and dated exceptions. This is separate from published shifts, clock punches, and leave/absence records.

## Purpose

Let a worker state when they are generally available or unavailable, and optionally submit a dated exception. Availability is an input to human roster planning; it is not a shift, a punch, an attendance signal, a leave approval, or a disciplinary record.

## Proposed records

### AvailabilityPreference

- `id`: stable opaque identifier.
- `venue_id`: server-owned tenant key; never accepted as an authorization selector from an untrusted client.
- `employee_id`: venue-scoped worker identity.
- `weekday`: integer 0–6 using Python's `date.weekday()` convention (Monday=0 … Sunday=6). This is the persisted/API contract for v1; do not mix it with ISO weekday numbering (Monday=1 … Sunday=7).
- `start_local_time`, `end_local_time`: local wall-clock times; start must differ from end.
- `timezone`: IANA timezone of the venue (for example `Europe/Brussels`), resolved from trusted venue configuration.
- `preference`: `available` or `unavailable`.
- `effective_from`, `effective_until`: inclusive local calendar dates; optional end date must not precede start.
- `created_at`, `updated_at`: server-generated UTC instants.
- `revision`: monotonically increasing integer for optimistic concurrency.

### AvailabilityException

- `id`, `venue_id`, `employee_id`: same identity and tenant rules.
- `starts_at`, `ends_at`: timezone-aware instants; require end after start.
- `preference`: `available` or `unavailable`.
- `note`: optional short worker-authored text; no diagnosis or sensitive health detail.
- `status`: `submitted`, `withdrawn`, or `acknowledged`; acknowledgement records receipt only and is not approval of leave.
- `created_at`, `updated_at`, `revision`: server-generated provenance and optimistic concurrency.

## Invariants

0. Weekday numbering is consistently zero-based (Monday=0 through Sunday=6) across domain validation, SQLite persistence, and occurrence resolution. Any future external ISO-8601 representation must convert explicitly at the boundary and must not be stored or passed through unchanged.

1. Derive venue and actor identity from the authenticated server session. Employees may read and amend only their own preferences; authorized roster managers may read the venue's planning inputs. Cross-venue identifiers must not reveal record existence.
2. Every mutation requires the caller's expected revision. A stale revision returns a conflict and leaves the stored record unchanged; no last-write-wins overwrite.
3. Validate weekday range, enum values, date order, time syntax, and interval order on the server. Reject malformed, naive, or ambiguous instants rather than guessing a timezone.
4. Recurring local-time windows are interpreted in the venue's configured IANA timezone. DST gaps/folds require an explicit deterministic policy before schedule generation; never silently shift a worker's submitted preference.
5. Availability may overlap other preferences. The roster planner must surface conflicts for human resolution rather than silently selecting a winner.
6. A preference is not a guarantee of work, an approved leave request, an actual attendance record, or permission to create a shift. Published roster changes remain a separate manager-authorized workflow with its own revision and audit.
7. Do not infer availability from clock-in data, location, camera footage, task completion, or other behavioural signals.
8. Keep a minimal append-only change history: actor, action, record ID, prior/new revision, and server timestamp. Do not copy free-text notes into general manager analytics.
9. Use fictional workers in development. Apply retention and employee-access/correction policy before production use.

## API boundary (future, authenticated Python application only)

- `GET /api/v1/me/availability`: employee's own recurring preferences and exceptions.
- `PUT /api/v1/me/availability/{id}`: create/update own preference with `expected_revision`.
- `POST /api/v1/me/availability-exceptions`: submit a dated exception.
- `DELETE /api/v1/me/availability-exceptions/{id}`: withdraw own pending exception; preserve its audit event.
- Manager roster-read API may return only the minimum planning fields for employees in the manager's server-authorized venue.

No public route is authorized by this document. Do not add a client-supplied `venue_id` filter, mobile punch capability, external notification, payroll effect, or automatic schedule publication.

## Focused acceptance tests required before implementation

- Employee A cannot read, mutate, or infer Employee B's records.
- A manager from Venue A cannot read Venue B's preferences.
- A client-supplied venue identifier cannot change the session-derived tenant.
- Stale revisions fail without changing data; concurrent updates cannot overwrite each other.
- Invalid weekday, reversed dates, malformed times, naive timestamps, and end-before-start intervals are rejected.
- DST gap/fold cases follow a documented policy and are not silently normalized.
- Overlapping preferences remain visible as conflicts; no implicit precedence is applied.
- Withdrawing an exception preserves its audit history and does not mutate published shifts.
- Availability records never change clock-in/presence status or create payroll/leave outcomes.

## Dependencies and release gates

Implementation depends on verified staff identity/session/RBAC and venue timezone configuration, followed by persistence and audit primitives. Before enabling employee access, verify Belgian employment and collective-agreement requirements for the actual employer/worker category, applicable work regulations, GDPR purpose/retention/access rules, and a transparent employee correction process. Availability must remain a planning aid, not automated employee scoring or an adverse decision input.

This contract is an internal engineering design, not legal advice, a statement of compliance, or an enabled feature.
