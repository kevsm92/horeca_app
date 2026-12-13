# Operational KPI series contract (v1)

Status: design contract for the existing framework-neutral `horeca_ops` KPI slice. This document does not authorize an HTTP route or claim live data availability.

## Scope

Define one manager-facing, read-only time-series response for operational metrics. It is intentionally limited to source semantics and privacy boundaries; it does not add a web server, poller, database table, or external integration.

## Request model

`GET /api/v1/manager/operational-series?metric=<metric>&from=<RFC3339>&to=<RFC3339>&bucket=<hour|day>`

This is a proposed route only. It must not be exposed until the existing Python HTTP application has authenticated sessions, server-derived venue context, manager authorization, CSRF/origin protections for cookie-authenticated requests, and negative tenant-isolation tests.

Allowed initial metric identifiers (only when a verified source adapter exists):

- `orders.accepted_count`
- `kitchen.open_ticket_count`
- `tables.occupied_count`
- `reservations.confirmed_count`
- `sales.order_value_cents`

Do not infer any metric from unrelated UI state. In particular, order value is not captured revenue and must never be labelled as revenue or payments received.

## Response semantics

Each bucket carries an RFC3339 interval start and a source status:

- `available`: source adapter queried successfully; `value` is an integer count or integer cents, including explicit zero.
- `unavailable`: no trustworthy source exists; omit `value` and provide a stable reason code.
- `stale`: source returned data older than the metric's configured freshness limit; retain the observation timestamp and mark it stale.
- `forbidden`: caller lacks manager permission; do not return partial sensitive data.
- `error`: adapter failed; omit `value`, return a non-sensitive stable reason code.

Never encode missing data as zero. Each series includes `unit`, `currency` only for monetary values, `source_as_of`, `generated_at`, and `venue_timezone`. Timestamps are timezone-aware; bucket boundaries are calculated in the venue's configured IANA timezone, including DST transitions. Storage and comparisons use instants, not naive local timestamps.

## Privacy and authorization invariants

1. Venue identity is resolved from the authenticated server-side principal, never from a caller-supplied venue identifier.
2. Authorize the manager capability before querying any metric source.
3. Aggregate only; do not return employee names, individual attendance histories, health/absence details, or per-person productivity.
4. Actual clocked-in headcount must derive only from valid open kiosk punch events. Scheduled shifts are a separate metric and must not imply presence.
5. Use integer cents for money; do not use floating-point currency.
6. Bound date range and bucket count server-side to prevent unbounded queries.
7. Emit audit metadata for privileged reads without logging session secrets or unnecessary personal data.

## Focused acceptance cases for implementation

- Explicit zero remains `available` with value 0.
- Missing adapter yields `unavailable` with no numeric value.
- Stale observation is not presented as current.
- A venue-A manager cannot query venue-B aggregates, even by manipulating query parameters.
- A non-manager receives forbidden without metric payload.
- DST spring-forward and fall-back produce correctly ordered, non-overlapping instant intervals.
- Order value is labelled `EUR cents`, never captured revenue.
- Scheduled staff and clocked-in staff remain distinct.

## Release gate

Before implementing or exposing this contract, inspect the actual Python package and test harness, map each metric to a verified source, add focused adapter/authorization tests, and run the repository's documented test command. Keep all fixtures fictional. No live integrations, public deployment, payment activation, or additional spend.
