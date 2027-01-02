# Venue-scoped weekly roster read contract (design increment)

Status: proposed contract; not an implemented or exposed HTTP endpoint.
Date: 2026-12-27
Scope: one manager-authorized, read-only weekly roster query. This does not implement roster writes, attendance punches, a public API, or UI.

## Contract

- Route proposal: `GET /api/v1/venues/current/roster?week_start=YYYY-MM-DD`.
- The authenticated server session resolves the venue and actor. A caller-supplied venue identifier is never an authority source; reject attempts to override the active venue.
- Require an active manager/roster-read grant for that venue. Return 401 when unauthenticated and 403 when the grant is absent. Do not reveal whether another venue's staff or shifts exist.
- `week_start` is the Monday date in the venue's configured IANA timezone. Reject invalid dates and non-Monday dates with 400. Calculate the seven local calendar-day boundaries in that timezone, then query using the corresponding UTC instants; this preserves 23/25-hour DST days.
- Response metadata includes `venue_timezone`, `week_start`, `week_end_exclusive`, `generated_at` (UTC), `source_as_of` when known, and a roster revision/snapshot identifier.
- Each shift includes stable shift/staff IDs, display name, role/station labels, scheduled start/end instants, and an explicit attendance state: `not_clocked_in`, `clocked_in`, `clocked_out`, or `unknown`. Scheduled presence must never imply actual attendance. A missing punch source is `unknown`, not `not_clocked_in`.
- Include shifts intersecting the requested week, including cross-midnight shifts; preserve original instants rather than truncating them to day cells. A staff member may have multiple shifts in the week.
- Empty roster is a successful empty result. Unavailable source data must be represented explicitly and must not be serialized as an empty roster or zero shifts.
- Return only the minimum staff fields needed to display the roster. Exclude pay rates, absence reasons/diagnoses, private contact details, and unrelated HR records.

## Snapshot and consistency rules

- Reads are venue-scoped in every query predicate, not filtered after fetching.
- A response represents one consistent roster revision. If a write races the read, return either the complete old revision or complete new revision; never a partial mixture.
- The revision identifier is opaque and monotonically changes on accepted roster mutations. It is not a substitute for authorization.
- All timestamps are timezone-aware. Persist instants in UTC and retain the venue IANA timezone for calendar interpretation.

## Focused acceptance tests required before implementation is exposed

1. Unauthenticated request returns 401.
2. Authenticated non-manager/insufficient-grant request returns 403.
3. Venue A manager cannot read venue B staff or shifts, including by query/path manipulation.
4. A scheduled shift without a punch remains scheduled and is not counted as actually present.
5. Missing attendance source yields `unknown`, not a fabricated zero/present state.
6. Empty but available roster returns an explicit empty collection; unavailable roster returns an unavailable status.
7. Monday-to-Monday range includes all seven venue-local days and excludes the next Monday boundary.
8. DST transition week uses correct local boundaries and UTC instants.
9. Cross-midnight and multiple shifts are retained without date truncation.
10. Concurrent roster mutation cannot produce a mixed-revision response.
11. Serialized fields exclude compensation, diagnosis, personal contact data, and other privileged HR attributes.

## Security and product boundaries

- This contract is a design artifact only. Do not expose it as an unauthenticated FastAPI route.
- No mobile clock-in/out: attendance events remain subject to the approved kiosk-only boundary.
- No external notifications, payroll actions, employee scoring, automatic discipline, or real staff data.
- Any future create/edit/publish endpoint needs manager authorization, expected-revision conflict checks, audit provenance, and explicit validation before it is considered safe.
- Run the focused contract tests and the existing Python suite in the implementation environment before claiming this feature is implemented. No deployment is authorized by this document.
