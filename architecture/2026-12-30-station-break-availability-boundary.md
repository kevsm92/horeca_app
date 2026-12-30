# Station availability and active-break semantics — 2026-12-30

## Scope

Define the next safe workforce increment after the 2026-12-30 station coverage and break-event primitives: distinguish an employee who is clocked in from one who is currently available to cover a station because an open break is in progress.

This is a contract/design increment only. The current station coverage API and the break-event reducer are not changed by this document.

## Why this distinction is required

The existing station coverage projection reports scheduled headcount and actual open kiosk-punch headcount. An employee can remain clocked in while taking a break. Therefore, the current `actually_present_staff` measure is an attendance fact, not a measure of active station capacity. Re-labeling it as available capacity would overstate operational coverage.

## Proposed additive projection

Keep existing fields and their meanings unchanged. Add a separately versioned projection with these station-level values:

- `scheduled_staff`: distinct staff with an active shift assigned to the station at the query instant.
- `clocked_in_staff`: distinct staff with an active shift and an open, valid kiosk attendance interval at the query instant. This remains an attendance count and may include staff on break.
- `on_break_staff`: distinct clocked-in staff whose shift-bound break state is open at the query instant.
- `available_staff`: distinct clocked-in staff with no open break at the query instant.
- `break_state_available`: explicit completeness indicator for the break-event source. If break data is missing, corrupt, or not fully replayable for the interval, report availability as unknown/null rather than treating missing events as proof that no break is open.

The invariant is `0 <= available_staff <= clocked_in_staff <= scheduled_staff` for a complete source snapshot. Where staff can be assigned to multiple stations, counts remain station-local and must not be summed into a venue-wide unique-person count without a separate deduplication pass.

## Temporal and integrity rules

1. Evaluate shift and break intervals at one server-selected, timezone-aware instant. Do not accept the reporting instant or venue identifier as an authorization input from the client.
2. A break is bound to the exact venue, staff identity, and shift identity. A break from another shift or venue must never affect this station's count.
3. An open break removes that staff member from `available_staff`, but does not erase their clocked-in attendance fact.
4. A completed break contributes no active-break exclusion after its accepted END event.
5. Exact duplicate event IDs remain idempotent. Reuse of an event ID with different payload remains an integrity error.
6. Missing, invalid, conflicting, or incomplete break history yields an explicit unknown state for availability. Do not silently interpret it as zero breaks.
7. Break corrections must use the separately authorized, manager-reviewed correction workflow with provenance. Do not rewrite event history, backdate events, or fabricate an END event to make a station appear staffed.
8. No employee-level break details are needed in the manager station summary. Return station aggregates only, with small-cohort privacy controls applied by the authenticated reporting layer.

## API and UI contract guidance

- Introduce an additive versioned response or a new projection endpoint; do not silently change the meaning of the existing `actually_present_staff` field.
- Distinguish `available` from `unknown` in the manager dashboard. Unknown must not render as zero or as a healthy/fully staffed state.
- Include source freshness and aggregation timestamp. A stale snapshot must be visibly stale and must not be presented as live.
- Station targets remain venue-configured planning inputs, not statutory staffing minima. A shortfall is an operational prompt for a manager, never an employee score or automatic disciplinary trigger.
- Employee names, break timestamps, medical/absence information, and individual attendance records are outside this station-level response.

## Focused acceptance tests for the implementation increment

1. One scheduled, clocked-in worker with no break events is available.
2. The same worker with a valid open break is clocked in but not available.
3. An accepted END event restores availability at an instant after the END.
4. A break event for another venue, staff member, or shift does not affect the station.
5. Missing break source yields `available_staff = null` (or an explicit unavailable status), not the same result as an empty, verified event stream.
6. Duplicate event delivery does not double-count or change the result.
7. Conflicting event IDs, invalid transition order, or incomplete replay produce a fail-closed unknown/error state.
8. Two station assignments for one worker are station-local; venue-wide summaries deduplicate the worker.
9. Existing `scheduled_staff` and `actually_present_staff` outputs retain their current semantics.

## Implementation boundary and blockers

The latest `develop` head already contains the station coverage aggregate, venue-configured station target assessment, and shift-bound break-event state machine. This document avoids reimplementing those increments. The repository source was inspected remotely, but no local checkout or executable test environment is available in this run. Consequently, no Python tests, lint, or runtime checks are claimed. Implement the additive projection only in a later run with a local source checkout and focused tests, or an equivalent verified CI workflow.

No camera, mobile punch, external service, real staff data, deployment, or paid dependency is introduced.
