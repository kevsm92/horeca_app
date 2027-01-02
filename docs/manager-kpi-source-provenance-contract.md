# Manager KPI source-provenance contract

Status: design increment; no runtime endpoint or source adapter is claimed by this document.
Scope: one contract for trustworthy operational KPI aggregation under issue #4.

## Metric envelope

Every metric returned to a manager view must use this envelope:

- `key`: stable, versioned metric identifier.
- `value`: non-negative integer/count or integer minor-unit amount; nullable when unavailable.
- `unit`: explicit unit (for example `count` or `EUR_cent`).
- `availability`: one of `available`, `unavailable`, `forbidden`, `stale`, `mock`.
- `source`: stable source identifier and source schema version.
- `as_of`: timestamp of the underlying observation in RFC 3339 with offset.
- `refreshed_at`: timestamp when the aggregation was computed, RFC 3339 with offset.
- `reason`: bounded machine-readable reason when value is null or data is not current.

A numeric zero is valid only when the source query completed successfully for the requested venue and interval and returned zero qualifying records. Missing tables, adapter errors, authorization failures, incomplete periods and absent source systems must never be coerced to zero.

## Source-specific rules

| KPI | Permitted source evidence | Prohibited inference |
|---|---|---|
| Staff present | Explicit, valid kiosk clock-in event not superseded by clock-out | Scheduled shift is not attendance |
| Scheduled staff | Published roster revision covering the requested instant | Draft/unpublished shifts are not scheduled |
| Orders | Accepted order records with venue and event timestamps | Browser fixture counts are not live orders |
| Kitchen tickets | Persisted ticket state and transition timestamps | Order count is not open-ticket count |
| Occupied tables | Active seating-session assignment to a physical venue table | Reservation alone is not occupancy |
| Reservations | Persisted reservation state and venue-local interval | Waitlist entries are not confirmed bookings |
| Sales | Verified finalized sale ledger, explicitly identified as sales | Order value, tips, authorization or mock payment is not captured revenue |

## Aggregation and authorization invariants

1. Resolve venue identity from the authenticated server-side principal; ignore any client-supplied venue identifier for authorization or query scoping.
2. Authorize the requested KPI set before querying source records. Return a forbidden state without disclosing whether another venue has matching records.
3. Apply venue scope in every source query, not only in response formatting.
4. Use half-open time windows `[start, end)` with explicit venue timezone and offset-aware boundaries. Return the resolved interval and timezone.
5. Preserve source event time separately from aggregation/refresh time. Never manufacture a current timestamp for old or fixture data.
6. If only some sources are ready, return each metric's own availability state; do not make the entire dashboard appear complete.
7. Mark synthetic fixtures as `mock`; never label them `live`.
8. Do not expose employee-level attendance detail through an aggregate KPI permission. Detailed roster/attendance reads require their own manager authorization.
9. Do not derive employee scores, rankings, disciplinary flags or productivity judgements from these aggregates.

## Suggested response shape

```json
{
  "contract_version": "1",
  "venue_timezone": "Europe/Brussels",
  "interval": {
    "start": "2026-12-22T00:00:00+01:00",
    "end": "2026-12-23T00:00:00+01:00"
  },
  "metrics": [
    {
      "key": "staff.present",
      "value": null,
      "unit": "count",
      "availability": "unavailable",
      "source": "kiosk-attendance.v1",
      "as_of": null,
      "refreshed_at": "2026-12-22T15:00:00+01:00",
      "reason": "source_not_integrated"
    }
  ]
}
```

The example is illustrative synthetic contract data, not a live operational response. In production, a missing source observation should keep `as_of` null; `refreshed_at` records only the aggregation attempt.

## Focused acceptance tests required with implementation

- Successful query with zero rows returns `available` and value `0`.
- Missing/unconfigured source returns null and `unavailable`, never zero.
- Stale source retains its original `as_of` and returns `stale`.
- A source exception affects only its own metric and is not converted into zero.
- A principal for venue A cannot obtain counts or existence signals from venue B.
- A scheduled but not clocked-in worker contributes to scheduled count only.
- An active clock-in with no published shift is handled according to the attendance policy and is not silently discarded.
- Order value and captured revenue use distinct keys and distinct verified sources.
- Mock fixtures remain visibly marked `mock` under every date-range selection.
- Daylight-saving transitions preserve the half-open interval and correct venue-local boundaries.

## Implementation boundary

This repository's verified README describes the operational KPI slice as framework-neutral and explicitly says it has no public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain release-gated. This document does not relax those gates. No endpoint, database migration, production data access, deployment or external integration is authorized by this increment.
