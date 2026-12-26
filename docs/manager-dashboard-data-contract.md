# Manager dashboard: KPI source contract

Status: implementation contract for the next operational-statistics API increment.
Scope: source freshness and unavailable-state semantics only. This document does not claim that a live HTTP endpoint or source adapter exists.

## Required response envelope

Each KPI observation must carry:
- `key`: stable allow-listed metric identifier;
- `value`: non-negative integer or decimal only when a verified source produced a value;
- `unit`: explicit unit (for example `count` or `EUR`);
- `state`: one of `available`, `empty`, `unavailable`, `stale`, `forbidden`, or `mock`;
- `as_of`: source event/aggregation watermark in RFC 3339 with offset;
- `generated_at`: server generation time in RFC 3339 with offset;
- `source`: stable source identifier, never a credential or raw connection string.

A missing source must not be represented as numeric zero. `empty` means the source was queried successfully and the result set was genuinely empty; `unavailable` means no trustworthy source/value could be obtained. `forbidden` must not disclose whether protected records exist. `mock` must remain visibly identified as synthetic and must never be labelled live.

## Metric-specific safeguards

| Metric | Permitted source | Semantics |
|---|---|---|
| Staff present | Explicit clock-in events not superseded by clock-out | Never infer presence from a scheduled shift |
| Scheduled staff | Published roster snapshot | Keep separate from actual presence |
| Orders accepted | Verified order lifecycle events | Count accepted orders, not draft carts |
| Open kitchen tickets | KDS ticket state | Missing KDS source is unavailable, not zero |
| Occupied tables | Active seating sessions | Do not infer occupancy from reservations |
| Sales/order value | Verified order totals | Label order value separately from captured revenue |
| Captured revenue | Verified payment settlement records only | Remain unavailable while payments are mock-only |

## Time and freshness

- Store source event instants with explicit offsets; aggregate in the venue's configured IANA timezone.
- Return both the aggregation watermark (`as_of`) and response generation time (`generated_at`).
- Define freshness thresholds per source/metric configuration; do not silently reuse a global threshold or invent a default.
- When the threshold is exceeded, preserve the last known value only with state `stale` and its original `as_of`; do not present it as current.
- Do not fabricate historical series points. A period with no verified observations is a gap/unavailable state, not an interpolated zero.
- For cross-midnight shifts and daylight-saving transitions, use timezone-aware instants and venue-local calendar boundaries.

## Authorization and tenant boundary

- Resolve venue scope from the authenticated server-side principal and its grants; never trust a venue ID supplied by the browser as authority.
- Require the manager permission for roster and operational KPI reads. Apply the same venue predicate to every source query.
- Return a generic forbidden response for unauthorized access; do not leak cross-venue existence or counts.
- Do not expose employee health/absence details, wage data, personal contact data, or per-person productivity scores in this dashboard contract.
- No mobile punch flow is implied; attendance capture remains kiosk-only under the approved boundary.

## Focused acceptance cases for implementation

1. A successful empty query returns `state=empty` and a zero count only where the metric's semantics define a count.
2. A missing/unconfigured source returns `state=unavailable` with `value=null`.
3. A delayed source returns `state=stale`, retaining the original source watermark.
4. A mock source returns `state=mock` and is visibly distinguishable from production observations.
5. A scheduled shift without a clock-in event does not increase staff-present.
6. A clock-in event can increase staff-present independently of the roster schedule.
7. Order totals never populate captured-revenue metrics.
8. A manager authorized for venue A cannot retrieve venue B observations, even by changing request parameters.
9. A non-manager cannot distinguish an empty venue from a venue containing protected data.
10. DST and cross-midnight aggregation use venue-local boundaries without duplicate or missing instants.

## Delivery boundary

This is a contract, not evidence that these tests or endpoint implementations already exist. Implement the envelope and focused tests alongside each verified source adapter before describing any KPI as live. Keep the service offline/local until authentication, CSRF, venue isolation, authorization, secret hygiene and relevant tests have been verified.
