# Staff availability preferences — domain contract

**Status:** design-only, synthetic-data scope  
**Roadmap date:** 2026-12-17  
**Target:** `develop`  
**Scope:** employee-declared recurring and date-specific availability, as an input to roster planning. This is not a shift, attendance, absence, or performance record.

## Boundary and semantics

Availability expresses when a worker says they can or prefer to work. It MUST NOT be interpreted as proof of attendance, contractual working time, a leave request, or permission to schedule. A roster manager remains responsible for checking contract, rest, working-time, qualifications, station coverage, and applicable Belgian sector rules before publishing a shift.

Use three distinct values:

- `available`: employee says they can work in the interval.
- `unavailable`: employee says they cannot work in the interval.
- `preferred`: employee expresses a preference, not a hard constraint.

An omitted interval means **unknown**, never available.

## Proposed persistence shape

A future venue-scoped record:

| Field | Type / rule |
|---|---|
| `id` | Stable opaque identifier |
| `venue_id` | Server-derived tenant scope; never accepted as authority from request body |
| `staff_id` | Foreign key to an active staff identity in the same venue |
| `kind` | `available` / `unavailable` / `preferred` |
| `starts_at`, `ends_at` | ISO-8601 timestamps with explicit offset; end strictly after start |
| `recurrence` | Optional bounded weekly rule; explicit timezone identifier required |
| `effective_from`, `effective_until` | Optional local-date bounds for recurrence |
| `note` | Optional short employee-authored operational note; no health diagnosis or sensitive personal detail |
| `created_at`, `updated_at` | Server timestamps |
| `revision` | Monotonic integer for optimistic concurrency |
| `created_by` | Authenticated actor provenance |

Do not store an inferred reason for unavailability. Health-related details are out of scope; sickness absence belongs in a separately authorized minimal HR workflow storing only permitted status/date information.

## Validation and conflict rules

1. Require timezone-aware timestamps and a valid IANA venue timezone for recurring local-time rules.
2. Reject zero/negative intervals, malformed recurrence, unsupported recurrence horizons, and intervals beyond a configurable planning horizon.
3. Normalize instants to UTC for overlap checks while preserving the venue timezone and original local recurrence semantics.
4. Allow an employee to replace their own future availability; manager corrections require a distinct privileged action and audit reason.
5. On update, require `expected_revision`; return a conflict rather than silently overwriting a concurrent edit.
6. Overlapping declarations of different kinds for the same staff member must be surfaced as a conflict for resolution, not resolved by arbitrary precedence.
7. Availability never creates, edits, or publishes a shift. Roster validation must separately enforce working-time and qualification rules.

## Authorization and privacy

- Employee: read and edit only their own availability within their authenticated venue.
- Roster manager: read venue availability and propose a correction through an auditable manager action.
- HR privilege is not implied by roster-manager access.
- Resolve `venue_id` and employee identity from the authenticated principal/session, not client-supplied identifiers.
- Log actor, timestamp, target, action, and revision; do not log free-text notes.
- Provide employee-visible change history and a correction route.
- Apply a documented retention period and delete/aggregate expired preferences when no longer needed for scheduling or dispute obligations.

## Scheduling interaction

The roster planner may use availability as a warning or candidate filter, but must display its source and freshness. A manager override requires explicit acknowledgement and an audit event. Do not rank employees, infer reliability, penalize a worker, or automatically reject a shift based on preference data.

## Focused acceptance tests required before implementation

- Cross-venue staff identifier cannot be read or changed.
- Employee A cannot read or edit Employee B's preferences.
- Missing interval remains unknown.
- Offset-aware and daylight-saving transition intervals normalize without losing venue-local recurrence meaning.
- Conflicting overlapping declarations are rejected or surfaced for resolution.
- Stale `expected_revision` returns conflict and preserves the winning revision.
- Availability edits never mutate roster or punch records.
- Notes and audit output exclude diagnosis and unnecessary personal data.

## Dependencies / release gates

This contract depends on a verified staff identity and authenticated venue principal, neither of which is established by this document. Implement persistence and HTTP routes only after those foundations and their negative authorization tests are present. No public endpoint, real staff records, notifications, payroll output, or paid dependency is authorized by this milestone.
