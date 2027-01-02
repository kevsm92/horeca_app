# Manager KPI time-series query contract

Status: design-only contract; no HTTP route or live source adapter is claimed.
Date: 2026-12-26. Scope: one issue #4 increment — trustworthy, venue-local KPI trend windows.

## Purpose

Define the semantics for manager dashboard trend queries so a chart cannot manufacture historical values, conflate order value with captured revenue, or present missing data as zero. This contract is separate from the roster revision contract.

## Query and response shape

Proposed manager-only endpoint, gated on the existing Python HTTP security prerequisites:

`GET /api/v1/manager/metrics/timeseries?metric=accepted_orders&from=2026-12-21&to=2026-12-27&bucket=day`

- Resolve venue exclusively from the authenticated principal's active venue grant.
- Require manager/owner authorization; never accept a venue identifier in query parameters.
- Accept inclusive venue-local calendar dates and an allow-listed metric/bucket pair.
- Return the venue IANA timezone and explicit UTC boundaries used for the query.
- Return one point per bucket with `period_start`, `period_end`, `status`, nullable `value`, `unit`, `source_as_of`, and `source_kind`.
- Allowed statuses: `available`, `unavailable`, `stale`, `forbidden`, `not_configured`. An available zero is `status=available,value=0`; missing data is never represented as zero.
- `source_kind` must distinguish `synthetic` from `operational`. Synthetic fixtures must never be labelled live.
- Reject unsupported metric/bucket combinations and date spans outside a bounded server policy with 422. Do not silently widen or truncate the requested interval.

## Metric semantics

| Metric key | Meaning | Unit | Explicit exclusion |
|---|---|---|---|
| `accepted_orders` | Count of orders accepted in the bucket by trusted event timestamp | orders | Draft, rejected, voided orders |
| `open_kitchen_tickets` | Snapshot count at bucket end, only if ticket state history supports reconstruction | tickets | Do not derive historical snapshots from current state |
| `occupied_tables` | Snapshot count at bucket end from verified seating sessions | tables | Reservations and scheduled table plans are not occupancy |
| `scheduled_staff` | Count of distinct staff with a scheduled shift overlapping the bucket | people | Does not imply clocked-in presence |
| `clocked_in_staff` | Count of distinct staff with an open, trusted kiosk punch at bucket end | people | No schedule-based inference; no mobile punches |
| `order_value_cents` | Accepted order line totals in integer EUR cents, with documented void/refund treatment | EUR cents | Not captured revenue |
| `captured_revenue_cents` | Successfully captured payment amounts only, if a verified payment ledger exists | EUR cents | Unavailable while only mock payment adapters exist |

Metrics without a trustworthy source or reconstructable event history return `not_configured` or `unavailable`; they must not be estimated from unrelated tables or browser state. Currency is always EUR cents in storage and response; format only at presentation.

## Time and aggregation rules

- Store event instants in UTC; bucket by the venue's IANA timezone.
- Daily buckets follow local midnight boundaries, including 23-hour and 25-hour DST days. Return explicit UTC start/end instants for each bucket.
- Use the event's trusted server-side occurrence timestamp, not client clocks or ingestion time, unless the metric definition explicitly requires a snapshot.
- Never interpolate missing buckets. Return them with their actual status.
- A source watermark older than the configured freshness threshold is `stale`, with its timestamp visible; freshness thresholds are server configuration, not hidden chart assumptions.
- Do not compare unlike units on one axis. Do not sum snapshot metrics across time buckets.

## Authorization, privacy and failure behaviour

- Authenticate first, resolve venue server-side, authorize manager role, then query only that venue's aggregate records.
- Aggregate before serialization; never return staff names, individual punches, customer identifiers, order line details or health/absence data in this endpoint.
- Apply bounded date ranges and parameterized queries. A source outage returns a typed unavailable result, not fabricated zeros or a successful empty series.
- Do not expose this endpoint publicly until session security, CSRF/origin defenses, tenant isolation, RBAC, secret hygiene and negative tests are verified.

## Focused acceptance tests required with implementation

1. An available bucket with no qualifying events returns numeric zero and `available`.
2. An unconfigured or unavailable source returns null value and its explicit status, never zero.
3. Stale source watermark is marked stale and includes source timestamp.
4. Venue A manager cannot retrieve venue B aggregates by query manipulation.
5. Non-manager is forbidden; unauthenticated caller is unauthorized.
6. DST spring-forward and fall-back daily buckets use correct venue-local boundaries.
7. Order value and captured revenue remain distinct; mock payment events never count as captured revenue.
8. Occupancy uses seating sessions, not reservations; actual attendance uses kiosk punches, not scheduled shifts.
9. Date bounds, metric allow-list and bucket allow-list reject invalid or oversized requests.
10. No individual employee or customer records appear in the response.

## Implementation dependency and current boundary

The verified `develop` README describes a framework-neutral `horeca_ops` KPI slice and says there is no public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain release-gated. Source paths and runnable test commands were not discoverable from the accessible repository interface in this run. This document therefore records a contract only: no route, query, test run, live metrics or deployment is claimed. Next step is to locate the Python KPI domain and implement one metric against a verified source, beginning with accepted-order counts only if trusted event timestamps exist.
