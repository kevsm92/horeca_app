# Staff availability requests — v1 contract (2026-12-22)

Status: design contract only; no runtime implementation or HTTP exposure is claimed.
Data in examples is fictional. This increment is limited to employee-submitted availability preferences, not absence/medical records.

## Purpose and boundary

Allow a staff member to submit, amend, or withdraw availability preferences for a venue and a bounded planning period. A preference is not a leave request, an approved schedule, a shift swap, or a guarantee of work. Managers may read requests only for venues they are authorized to manage. No mobile clock punches, employee scoring, automatic discipline, or notifications to real people.

## Domain record

- `id`: opaque stable identifier
- `venue_id`: server-derived tenant identifier; never accepted as authority from the client
- `staff_id`: authenticated staff principal; self-service writes bind to this identity
- `starts_at`, `ends_at`: RFC 3339 timestamps with explicit offset; require end > start
- `preference`: `available` or `unavailable`
- `note`: optional short plain-text explanation; default omitted, length-limited, no diagnosis/health fields
- `status`: `submitted`, `withdrawn`, or `superseded`
- `revision`: monotonically increasing integer for optimistic concurrency
- `created_at`, `updated_at`: server-generated UTC timestamps

Do not infer a person's availability outside explicitly submitted intervals. Do not silently merge overlapping requests; preserve the submitted records and let the employee amend them explicitly.

## Operations and authorization

1. Employee creates a request for self within the active venue membership.
2. Employee may amend/withdraw only own request, supplying expected revision.
3. Manager reads requests only for the manager's server-resolved venue and an explicit date range.
4. A stale revision returns conflict without mutation. Cross-venue IDs return not-found (avoid existence disclosure).
5. A manager's roster publication remains a separate workflow; availability is advisory input and cannot itself create or change a shift.

Every mutation records actor, venue, request ID, previous/new revision, action and server timestamp in the existing append-only audit mechanism, if present. If no such mechanism exists, implementation must add one before enabling writes.

## Validation and privacy

- Require authenticated session and explicit staff/manager role authorization.
- Resolve tenant and staff identity from trusted server-side session/membership, not request payload.
- Enforce a bounded planning horizon and maximum interval duration in server configuration.
- Reject malformed timestamps, zero/negative intervals, unsupported preference values, oversized notes and stale revisions.
- Store no health diagnosis or sensitive reason. Explain to staff who can view requests and how long they are retained.
- Retention/deletion rules must be configured and legally reviewed before production use.
- No external messages, payroll effects, disciplinary flags, or automatic schedule decisions.

## Minimal acceptance tests for implementation

- Staff A can create and read own request; cannot read or mutate Staff B's request.
- Staff from Venue A cannot enumerate/read/write Venue B records, including by guessed IDs.
- Manager A can read Venue A requests but not Venue B.
- Client-supplied venue/staff identifiers cannot override authenticated context.
- End-at-or-before-start, malformed offset, excessive horizon, invalid enum and oversized note are rejected.
- Update with current revision succeeds once; replay with old revision conflicts and leaves data unchanged.
- Withdraw is idempotent or returns a documented conflict; it never deletes audit history.
- Availability requests do not alter roster, attendance, time punches, wages or payroll exports.

## Belgian legal/configuration note

This is not a legal rule engine. Before operational use, validate working-time, sectoral collective-agreement, work-regulation and privacy requirements for the actual employer and worker category. The Belgian FPS Employment page on working-time limits describes the general framework and exceptions; official guidance also records changes effective 1 June 2026 to work-regulation schedule frameworks and part-time minimum weekly duration. Sector-specific derogations and transitional details require qualified review; do not hardcode a universal shift rule from this note.

References checked 2026-12-22:
- FPS Employment, working time and rest periods: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and
- FPS Employment, modernisation effective 1 June 2026: https://werk.belgie.be/nl/news/modernisering-van-het-arbeidsrecht-vanaf-1-juni-2026-nieuwe-maatregelen-die-uitvoering-geven
- RSZ administrative instructions, horeca overtime changes: https://www.socialsecurity.be/employer/instructions/dmfa/nl/latest/instructions/salary/salary_exclusions/overtime_horeca.html

## Implementation dependencies

Inspect current staff identity/session, venue membership, role grants, audit storage, and migration conventions before coding. Reuse those components; do not introduce a second identity store. Add the contract and focused authorization/concurrency tests in the same increment as executable routes. Keep all endpoints private until those gates pass.
