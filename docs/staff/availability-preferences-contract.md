# Staff availability preferences — bounded domain contract

Status: design increment; not an enabled employee feature.
Date: 2026-12-23
Target: develop
Scope: employee-submitted availability preferences for a venue-scoped roster. Not a shift-swap, leave, absence, punch, or scheduling engine.

## Purpose
Allow staff to submit or revise preferred availability windows for a future planning period. A preference informs manager scheduling; it is not a promise of hours, a confirmed absence, or an instruction to change a published shift.

## Proposed aggregate
AvailabilitySubmission:
- id: server-generated opaque identifier
- venue_id: resolved from authenticated membership, never trusted from request JSON
- staff_id: resolved from authenticated employee identity for self-service; manager access requires separate permission
- period_start, period_end: inclusive ISO calendar dates, bounded by venue policy
- windows[]: local weekday/date and start/end local times; explicit overnight windows allowed
- venue_timezone: IANA zone from trusted venue configuration
- status: draft | submitted | superseded
- revision: monotonically increasing integer
- created_at, updated_at, submitted_at: server-generated UTC timestamps
- supersedes_id: optional prior submission identifier

Do not collect reasons, diagnoses, family details, or sensitive narrative. A future leave/absence workflow must be separate.

## State and write rules
1. Employee creates drafts only for their own staff identity and authorized venue.
2. Draft edits require the expected revision. A stale revision returns conflict without mutation.
3. Submit atomically transitions draft to submitted, records server time and actor, and increments revision.
4. Submitted records are immutable. Corrections create a linked successor and mark the prior record superseded; never rewrite history.
5. Managers read submissions only with venue-scoped roster permission. They cannot silently edit or submit for an employee.
6. Availability never creates, cancels, or alters a shift. Published roster changes remain a separate manager-authorized workflow with revision checks and audit events.
7. Never infer availability from attendance, location, task completion, or historical behaviour.

## API proposal — not implemented
- GET /api/v1/me/availability?period_start=YYYY-MM-DD&period_end=YYYY-MM-DD
- POST /api/v1/me/availability — create draft
- PUT /api/v1/me/availability/{id} — edit draft with If-Match: <revision>
- POST /api/v1/me/availability/{id}/submit — submit with If-Match: <revision>
- Manager read: GET /api/v1/manager/availability?period_start=...&period_end=...

All routes require authenticated sessions, CSRF protection for cookie-authenticated writes, server-derived venue membership, explicit role authorization, bounded date/window counts, input validation, and generic cross-tenant not-found behaviour. Do not expose routes until controls and negative tests exist. Client-supplied venue/staff IDs must not select authorization scope.

## Required focused tests before implementation is complete
- Employee A can read/write only their own submissions; employee B cannot enumerate or mutate A's IDs.
- Manager with roster-read permission reads only their venue; non-manager cannot use manager routes.
- Missing/expired session, invalid CSRF token, and revoked membership reject writes.
- Stale If-Match returns conflict; concurrent submits yield one accepted transition and no lost update.
- Submitted records cannot be edited in place; correction preserves original and links successor.
- Cross-midnight windows preserve local date semantics; invalid dates, reversed periods, excessive ranges and invalid timezone configuration are rejected.
- Submission does not mutate shifts, punches, payroll, absence or attendance records.
- Audit events contain actor, venue, action, target, revision and server timestamp, without unnecessary sensitive narrative.

## Belgian employment and privacy guardrails
Treat preferences as voluntary scheduling input, not a basis for automated scoring, sanctions, reduced pay, or adverse inference. Provide employee-visible history and correction path. Before operational use, validate the applicable joint committee/CCT, work regulations, notice requirements and venue-specific rules with qualified Belgian employment counsel or the competent social secretariat. FPS Employment guidance describes general working-time/rest rules while noting sectoral collective agreements can change details; do not hardcode a universal roster rule from a generic summary.

References checked 2026-12-23:
- FPS Employment, working time and rest periods: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and?id=39869
- FPS Employment, rest periods (Dutch): https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/rusttijden

## Explicit implementation blockers
The retrievable develop content in this run exposed the repository README but not the Python source tree or roster/availability persistence modules. This is a contract/specification only: no API, database migration, UI, executable tests, or production behaviour is claimed. Resume implementation only after the actual develop tree and test harness are retrievable. Keep data synthetic and execution local until authentication, CSRF, venue-isolation and RBAC gates are verified.
