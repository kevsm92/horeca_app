# Operational analytics: privacy and metric contract

Status: design contract for the synthetic-data development stage. This document does not assert that a live analytics API or production data source exists.

## Scope

Provide venue-scoped operational aggregates for an authenticated manager view. This increment defines the safe metric semantics and data-quality contract; it does not add a public endpoint, collect personal data, or infer employee performance.

## Metric envelope

Every metric returned by a future server-side aggregator must carry:
- `metric_key`: stable allow-listed identifier;
- `venue_id`: resolved by trusted server context, never a client-selected tenant;
- `period_start` and `period_end`: timezone-aware ISO-8601 instants;
- `generated_at`: server timestamp in UTC;
- `value`: numeric aggregate or null;
- `unit`: explicit unit (count, EUR cents, seconds, etc.);
- `source_status`: one of `available`, `unavailable`, `stale`, `partial`;
- `source_as_of`: latest source timestamp when known;
- `notes`: bounded machine-readable reason codes, not free-form personal data.

A measured zero is `value: 0, source_status: available`. Missing integration/source data is `value: null, source_status: unavailable`; never coerce missing data to zero or label it live.

## Initial allow-list

| Key | Definition | Required evidence |
|---|---|---|
| `orders.completed.count` | Completed orders in the selected venue and interval | Verified order state and event timestamp |
| `kitchen.open_tickets.count` | Tickets currently in an explicitly open kitchen state | KDS ticket state and observation timestamp |
| `reservations.active.count` | Reservations not cancelled/no-show and within the selected service window | Reservation state and venue-local service window |
| `tables.occupied.count` | Tables with an active seating session | Active session assignment; schedule alone is insufficient |
| `staff.scheduled.count` | Distinct staff with a published shift overlapping the instant/window | Published roster revision |
| `staff.clocked_in.count` | Distinct staff with a valid open clock-in event at the instant | Actual punch event; never infer from a shift |

Sales/revenue metrics remain excluded until order totals, refunds, currency and tax treatment are verified. No estimate may be presented as actual sales.

## Privacy and authorization

- Resolve venue from authenticated server-side membership; reject cross-venue selectors.
- Require manager permission for venue aggregates; do not expose individual punch histories in aggregate endpoints.
- Use minimum group sizes for any future breakdown that could single out a worker; default to venue totals and station totals only where operationally necessary.
- Do not calculate employee rankings, productivity scores, lateness penalties, inferred health attributes, or disciplinary recommendations.
- Do not include names, email addresses, absence reasons, diagnosis, wage rates, or free-text notes in analytics payloads.
- Record access to privileged aggregates with actor, venue, purpose/action, and timestamp; apply a documented retention period.
- All timestamps are instants with explicit offsets/UTC; render venue-local time only at the presentation boundary.

## Failure and freshness rules

- Missing source adapter: `unavailable`, null value.
- Adapter returns no records after a successful query: available zero.
- Partial source coverage: `partial`, with explicit reason and coverage bounds.
- Data exceeds a configured freshness threshold: `stale`; preserve the last source timestamp.
- Conflicting or malformed timestamps: reject the affected aggregate rather than silently normalizing it.
- A metric must not be called real-time unless the adapter documents its event latency and the response exposes `source_as_of`.

## Minimum acceptance tests for implementation

1. A manager in venue A cannot request or receive venue B aggregates.
2. A non-manager cannot read manager operational aggregates.
3. Scheduled staff and actually clocked-in staff produce different counts.
4. A scheduled shift without a punch never increments clocked-in count.
5. Empty verified source returns zero; missing source returns null/unavailable.
6. Stale and partial sources retain explicit status and timestamps.
7. No personal identifiers or HR-sensitive fields appear in aggregate responses.
8. Period boundaries are timezone-aware and deterministic across daylight-saving transitions.

## Dependencies / release gates

The inspected repository baseline did not expose a verifiable Python HTTP application, route authorization layer, metric source adapters, or automated test suite. Implement this contract behind authenticated, venue-scoped Python services only after those foundations and their negative tests are present. Do not publish an endpoint or deploy a backend on the basis of this document.

## Additional disclosure-control rules

- Keep default dashboard output at venue level. Station-level aggregation is permitted only where it serves a documented operational need and does not expose a person's activity by inference.
- Do not ship arbitrary universal small-cell thresholds. Before adding any subgroup, drill-down, or time-series granularity, document a venue/workforce re-identification assessment and have the disclosure rule reviewed. Until then, omit the breakdown rather than returning a suppressed-looking zero.
- Do not provide filters that let a manager subtract overlapping cohorts or adjacent time windows to reconstruct an individual worker's records. Bound query windows and restrict repeated differencing queries in the future service layer.
- Named roster visibility is a separate, purpose-limited shift-coordination feature, not an analytics drill-down. Analytics responses and exports must not carry staff IDs or punch-level timestamps.
- Audit analytics/export access with actor, venue, action, period, and timestamp; avoid copying metric payloads or personal data into the audit log. Define retention before enabling exports.
- Mark synthetic/demo data explicitly. An internal dashboard is not statutory reporting, payroll evidence, HACCP certification, or proof of legal compliance.

## Follow-up implementation slice

Add venue-authorized query services only after authenticated session, server-derived tenant scope, manager RBAC, CSRF/origin protection for state-changing routes, secret hygiene, bounded query limits, and negative cross-tenant tests are verified. Then add bounded time-series aggregates with UTC instants and venue-local display boundaries. No public backend or production data is authorized by this contract.
