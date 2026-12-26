# Manager operational KPI read contract (v1)

Status: proposed, offline contract only. This document does not assert that an HTTP route, authentication middleware, or live source adapter exists.

## Scope

Read-only manager overview data for one server-resolved venue. Python remains the application/runtime owner. The browser must not choose an authoritative venue identifier. No mobile attendance punches, writes, external notifications, payment capture, or payroll data are part of this contract.

## Response envelope

```json
{
  "schema_version": "1",
  "venue_timezone": "Europe/Brussels",
  "generated_at": "2026-12-12T14:00:00Z",
  "metrics": {
    "clocked_in_staff": {"state":"available","value":2,"as_of":"2026-12-12T13:58:00Z","source":"synthetic"},
    "scheduled_shifts_today": {"state":"available","value":4,"as_of":"2026-12-12T13:58:00Z","source":"synthetic"},
    "accepted_orders": {"state":"unavailable","value":null,"as_of":null,"source":null},
    "captured_revenue_cents": {"state":"unavailable","value":null,"as_of":null,"source":null}
  }
}
```

Metric states are exactly `available`, `unavailable`, or `stale`. An unavailable metric MUST have null value and no fabricated zero. Stale values may be displayed only with an explicit stale label and their source timestamp. `source: synthetic` MUST never be presented as live production data.

## Metric semantics

- `clocked_in_staff`: distinct active attendance sessions with a valid clock-in and no corresponding clock-out, evaluated at the metric's `as_of`; never derive from scheduled shifts.
- `scheduled_shifts_today`: shifts intersecting the venue-local calendar day. Cross-midnight shifts count when their interval intersects that day.
- `accepted_orders`: accepted orders only; unavailable until a verified order source is integrated.
- `captured_revenue_cents`: settled/captured amount only, integer EUR cents. Order subtotal/value is a different metric and MUST NOT be substituted.
- Each metric is independently available; one missing source must not suppress valid unrelated metrics.

## Authorization and isolation gates

1. Require an authenticated server-side session.
2. Resolve venue membership from the authenticated principal and server-side grants; reject client-supplied venue overrides.
3. Require an explicit manager permission for this aggregate read. Staff self-service grants are insufficient.
4. Apply venue scope inside every source query, not as a post-query filter.
5. Return 401 for no valid session and 403 for insufficient permission; do not reveal whether another venue has records.
6. Do not expose employee health/absence details, pay, private contact data, or individual performance rankings in this aggregate.
7. Emit an access audit event with actor, resolved venue, action, timestamp and outcome; do not log session secrets.

## Query and caching rules

- Read-only `GET`; no side effects.
- Venue timezone comes from trusted venue configuration. Timestamps are RFC 3339 with offset or UTC `Z`.
- Responses carry generation and per-metric source timestamps. Clients must not relabel old values as current.
- Cache keys, if later introduced, must include the server-resolved venue and authorization scope. Never share a venue's cached aggregate with another venue.
- Source adapter failure maps to `unavailable`, not zero and not a successful fabricated sample.

## Focused acceptance cases before exposing an endpoint

- unauthenticated -> 401; authenticated non-manager -> 403.
- manager of venue A cannot read venue B, including by query parameter/header manipulation.
- scheduled-but-not-clocked-in staff do not increment actual presence.
- an active clock-in does increment presence; a clock-out removes it.
- unavailable order/revenue sources return null values, not zero.
- order value never populates captured revenue.
- cross-midnight shifts are attributed to every intersecting venue-local date.
- all money fields are integer cents; no floating-point currency.
- source timestamps and venue timezone are preserved.

## Release boundary

This contract is not permission to expose a route. Implementation requires inspection of the current Python package, verified session/authentication and RBAC middleware, trusted venue resolver, source schema, and executable tests. Until those exist and pass, keep this contract offline and use fictional fixtures only.
