# Operational analytics metric contract (v1)

Status: design contract for the Python operational-statistics domain. This document does not claim that source adapters, authenticated routes, or dashboard integrations are implemented.

## Scope

Define safe semantics for manager-facing operational aggregates. The existing operational KPI slice is described in the repository README as framework-neutral, distinguishes explicit zero from unavailable source data, and counts actual clock-in records separately from scheduled staff. This contract extends those boundaries; it does not introduce a public endpoint or a new data collector.

## Metric envelope

Every metric result must carry:

- `metric_key`: stable, versioned identifier (for example `staff.clocked_in`, `orders.accepted`, `kitchen.open_tickets`, `tables.occupied`, `reservations.upcoming`, `sales.captured_eur_cents`).
- `value`: integer/count or integer minor currency units; absent when unavailable.
- `status`: one of `available`, `unavailable`, `stale`, `forbidden`, `empty`, `mock`.
- `source_as_of`: timestamp from the authoritative source, not request time.
- `computed_at`: server computation timestamp.
- `venue_timezone`: IANA timezone used for calendar bucketing.
- `window`: explicit half-open interval `[start, end)`.
- `definition_version`: version of the metric definition.

A genuine zero is `status=available,value=0`. Missing tables, unconnected adapters, denied permissions, stale snapshots and empty-but-valid windows must not be coerced to zero. A mock value must never be labelled live.

## Metric definitions and safeguards

| Key | Definition | Required source / exclusion |
|---|---|---|
| `staff.clocked_in` | Distinct active attendance sessions with a verified clock-in and no corresponding clock-out as of source time | Attendance/punch events only; scheduled shifts do not imply presence |
| `staff.scheduled` | Published shifts overlapping the requested window | Roster source; report separately from actual attendance |
| `orders.accepted` | Orders in accepted state within the documented event-time window | Order state history; exclude drafts and rejected orders |
| `kitchen.open_tickets` | Tickets in configured non-terminal kitchen states at source time | KDS ticket state; do not infer from accepted order count |
| `tables.occupied` | Active seating sessions at source time | Seating-session state; do not infer from reservations |
| `reservations.upcoming` | Confirmed reservations whose start falls in the requested future window | Reservation state; exclude cancelled/no-show records |
| `sales.captured_eur_cents` | Successfully captured payment amount net of successful refunds, grouped by capture/refund event time | Verified payment ledger only; never substitute order value, tips due, or pending authorizations |

Definitions must be reviewed when source state models change. Any unavailable source returns an explicit unavailable result with a stable reason code; it must not fabricate a trend series.

## Privacy and authorization

- Resolve venue scope on the server from the authenticated principal and authorized venue membership. Never accept a client-supplied venue identifier as authority.
- Require manager permission for aggregate operational views. Apply venue isolation before aggregation, not as a post-filter.
- Return aggregate counts and totals only. Do not expose employee-level attendance histories, names, absence reasons, diagnoses, wage rates, or payroll data through KPI endpoints.
- Do not calculate individual productivity scores, rank employees, infer health, or trigger discipline, pay adjustments, or penalties.
- If a chart bucket is too sparse to avoid revealing an individual's activity, suppress the bucket or return an explicit unavailable status according to a documented venue policy. Do not silently merge across venues.
- Keep audit events for privileged access and configuration changes; do not log session secrets or unnecessary personal data.

## Time, currency and trend rules

- Store event instants as timezone-aware UTC timestamps. Convert to the authorized venue's IANA timezone only when deriving calendar boundaries and labels.
- Use half-open windows to avoid double counting at adjacent boundaries. Define week start explicitly as Monday for roster-aligned reporting.
- Represent EUR as integer cents. Preserve currency code even where EUR is currently the only supported currency.
- A trend point must include its bucket boundaries and source status. Missing history is a gap, not an interpolated zero.
- For captured sales, distinguish gross captures, refunds, and net captured amount. Do not label order value as revenue.

## Acceptance checks before exposure

1. A verified zero remains distinguishable from unavailable, forbidden, stale, empty and mock.
2. A scheduled worker without a clock-in is not counted as present.
3. Venue A cannot observe Venue B's metrics, including through aggregate totals or time-series buckets.
4. An unconnected orders/KDS/tables/reservations/payment source produces unavailable status, never invented live figures.
5. Captured revenue is sourced from successful capture/refund events; order value and pending authorizations are excluded.
6. A non-manager principal cannot read manager aggregates.
7. No metric output contains employee names, absence details, health data, or individual performance rankings.

## Implementation boundary

This is a specification only. Before wiring metrics into a route, inspect the current Python package and persistence schema, then add authenticated manager authorization, server-derived venue context, source adapters, focused tests for the acceptance checks above, and only then connect the React dashboard. No public backend, live integration, real staff/customer data, or paid service is authorized by this document.
