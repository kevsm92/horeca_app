# Manager operational metrics: freshness and availability contract v1

Status: implementation contract; not an enabled HTTP API
Date: 2026-12-20
Target: `kevsm92/horeca_app` `develop`
Related: issue #4 (manager operational statistics and weekly roster)

## Purpose

Define the semantics shared by the Python operational-statistics domain and its future authenticated HTTP adapter. A dashboard must never turn missing, stale, unauthorized, or unverified source data into a plausible zero or a fabricated "live" value.

This contract is deliberately limited to source-state and freshness semantics. It does not claim that order, kitchen, table, reservation, sales, or attendance adapters are implemented or connected.

## Envelope

Every metric observation uses this logical envelope:

| Field | Type | Meaning |
|---|---|---|
| `metric_key` | stable string | Versioned metric identity, e.g. `attendance.clocked_in.v1` |
| `state` | enum | `available`, `empty`, `unavailable`, `stale`, or `forbidden` |
| `value` | typed value or null | Present only for `available` or `empty`; zero is a valid value |
| `unit` | string | Explicit unit, e.g. `people`, `orders`, `EUR` |
| `source_as_of` | RFC 3339 timestamp or null | Time represented by the underlying source, not response generation time |
| `observed_at` | RFC 3339 timestamp | When the trusted adapter read/validated the source |
| `generated_at` | RFC 3339 timestamp | When the API assembled this response |
| `venue_timezone` | IANA timezone | Server-configured venue timezone |
| `reason_code` | enum or null | Required for non-available states where applicable |
| `provenance` | safe source identifier | Adapter/source version, never credentials or raw SQL |

All timestamps include an explicit UTC offset. Persist/compare instants in UTC; render in the venue's configured IANA timezone. Do not derive the venue timezone from a browser or request-supplied venue identifier.

## State semantics

- `available`: a verified source read succeeded and a value is present. Numeric zero is valid.
- `empty`: the source is verified and the requested interval contains no qualifying records. Value may be zero or an empty collection.
- `unavailable`: no trustworthy value can be supplied (missing adapter, source error, incomplete migration, or unknown coverage). Value MUST be null.
- `stale`: a previously observed value exists but exceeds that metric's configured freshness policy. Value MAY be included only with its original `source_as_of` and an explicit stale state; clients must not label it live.
- `forbidden`: the caller lacks the capability for this metric. Do not disclose whether protected records exist; value MUST be null.

Suggested reason codes: `adapter_not_configured`, `source_timeout`, `source_error`, `coverage_unknown`, `source_timestamp_missing`, `freshness_limit_exceeded`, `permission_denied`. Keep diagnostic details in restricted server logs, not dashboard payloads.

A failed query is never `empty`. A stale value is never `available`. A scheduled shift is never evidence of clock-in. A submitted order or order value is never captured revenue.

## Metric-specific guardrails

| Metric | Unit / source requirement | Required distinction |
|---|---|---|
| Actual clocked-in staff | people; trusted attendance projection | Count explicit active attendance sessions only; exclude scheduled-only staff; expose projection freshness |
| Scheduled staff | people; published roster snapshot | Count shifts overlapping the requested instant/window; never call this actual presence |
| Upcoming shifts | shifts; published roster | Window and venue timezone explicit; cancelled/unpublished shifts excluded |
| Accepted orders | orders; verified order state | Define accepted states; exclude drafts and rejected/voided orders |
| Open kitchen tickets | tickets; verified KDS state | State set and source timestamp explicit; missing KDS adapter is unavailable |
| Occupied tables | tables; verified seating sessions | Occupancy derives from active seating sessions, not reservations or floor-plan presence |
| Sales/order value | integer euro cents; verified completed-sale ledger | Label order value separately from captured/settled revenue; refunds and voids require explicit treatment |

No metric should be displayed as live until its authoritative source, adapter, timestamp semantics, venue scope, and permission checks are implemented and tested.

## Query and response rules

1. The authenticated server context resolves the venue and timezone. Ignore client-supplied venue IDs for authorization and scope.
2. Authorize each metric capability before reading its source. A forbidden metric must not be fetched and then merely hidden in the UI.
3. Require a source timestamp for any value described as current. If the source cannot provide one, return `unavailable/source_timestamp_missing`.
4. Apply freshness thresholds per metric, not one global guessed TTL. Thresholds remain configuration pending measured source behaviour.
5. Include response `generated_at` separately from source timestamps. API latency must not make old data appear current.
6. Keep period boundaries explicit and timezone-aware. Use half-open intervals `[start, end)` to avoid double counting adjacent windows.
7. Return partial metric results only when each metric independently carries its own state; never collapse a partially unavailable dashboard into a single success flag.
8. Do not return names, payroll data, absence reasons, or other employee-level details in aggregate KPI payloads.

## Minimal acceptance cases for the future Python adapter

- A verified source count of zero returns `empty` (or `available` if the domain defines zero as a present observation), with value `0`; it is not null.
- An unconfigured adapter returns `unavailable`, null value and `adapter_not_configured`.
- A source exception returns `unavailable`, not zero and not an empty list.
- A missing source timestamp returns `unavailable/source_timestamp_missing`.
- An observation beyond its configured freshness limit returns `stale` and retains its original source timestamp.
- A non-manager caller receives `forbidden` without aggregate values.
- A scheduled shift without an attendance event contributes to scheduled count only, never clocked-in count.
- A client-supplied venue identifier cannot change the server-resolved venue scope.
- Cross-venue records are excluded even when identifiers collide.
- Every response timestamp is timezone-aware; interval boundaries are deterministic across daylight-saving transitions.

## Implementation boundary and blockers

The repository's current README describes the operational KPI slice as framework-neutral and explicitly says it does not expose a public HTTP endpoint. The inspected architecture also reserves actual attendance to the separate kiosk-only HORECA Time domain. Therefore this contract does not add a route, infer attendance, create live figures, or weaken the authenticated Python API gate.

Next dependencies: inspect and reuse the actual Python operational domain and SQLite schema; implement a server-resolved venue context and manager capability check; add focused Python tests for this envelope; then attach only verified source adapters. No public backend deployment until authentication, CSRF, tenant isolation, authorization, secret hygiene, and relevant tests are independently verified.
