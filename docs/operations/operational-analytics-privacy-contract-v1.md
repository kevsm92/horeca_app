# Operational analytics: privacy and provenance contract (v1)

Status: design contract for the manager KPI read model. Synthetic data only. This document does not authorize an HTTP route, production data access, or deployment.

## Scope

This contract governs aggregated manager-facing operational statistics for issue #4. It is deliberately separate from the weekly roster and from individual employee records.

## Metric envelope

Every metric returned to a manager must carry:

- `key`: stable, versioned metric identifier;
- `value`: numeric value only when a verified source query completed successfully (zero is a valid value);
- `unit`: explicit unit such as `count`, `EUR_minor`, or `minutes`;
- `status`: one of `available`, `empty`, `unavailable`, `stale`, or `forbidden`;
- `source_as_of`: timestamp of the underlying source snapshot, or null when unavailable;
- `computed_at`: server timestamp for this aggregation;
- `source`: stable internal source identifier, never a user-controlled table or SQL name;
- `currency`: `EUR` only for monetary metrics, with monetary values represented as integer cents.

A missing source, failed query, unauthorized source, or absent history MUST NOT be serialized as numeric zero. `empty` means a successful query over a valid interval found no events; `unavailable` means no trustworthy source exists or the query failed. `stale` requires a value plus its original source timestamp and an explicit freshness policy; it must never be labelled live. `forbidden` must not leak whether protected records exist.

## Allowed initial aggregate dimensions

- Venue (derived from the authenticated server-side principal, never from a caller-supplied venue identifier).
- Bounded time interval in the venue's configured timezone; persist and compare instants in UTC.
- Coarse operational category/status where the source domain defines it.

Do not group by employee identity, infer productivity, rank staff, or expose individual absence/health details in manager KPI aggregates. Staff presence is a count of valid clock-in events, not scheduled shifts. Scheduled coverage and actual attendance are separate metrics.

## Metric source rules

| Metric | Permitted source | Important distinction |
|---|---|---|
| Accepted orders | Persisted order state/events | Do not count browser demo orders |
| Open kitchen tickets | Persisted KDS ticket state | Unknown/missing KDS source is unavailable, not zero |
| Occupied tables | Active seating-session assignments | Do not infer from reservations |
| Reservations | Persisted reservation records | Booked is not seated |
| Order value | Persisted order line totals | Not captured revenue |
| Captured revenue | Verified payment settlement ledger only | Keep unavailable while payments are mocked |
| Staff present | Valid, non-revoked clock-in events | Never infer from roster |

No payment processor activation or real transaction is implied.

## Privacy and authorization gates

1. Authenticate the request and authorize the manager role before querying metrics.
2. Resolve venue scope from the authenticated principal on the server; ignore/reject tenant selectors from query/body input.
3. Apply venue scope inside every source query, not only in response filtering.
4. Return only aggregate values. Do not include names, staff IDs, raw event payloads, notes, health data, or free-text fields.
5. Keep privileged HR/absence data outside this operational read model.
6. Apply a documented minimum aggregation cohort before exposing any employee-derived breakdown. Until that threshold is independently approved, expose only venue-wide counts and no employee breakdowns.
7. Log access metadata (principal, venue, metric keys, interval, outcome) without copying sensitive source records into logs.
8. Bound intervals and result cardinality; reject malformed dates, inverted ranges, unsupported metrics, and excessive windows.
9. Use parameterized queries and stable allowlisted metric identifiers; never accept SQL identifiers from callers.
10. Do not cache across venue or authorization boundaries. Cache keys, if later introduced, must include venue, permission scope, metric version, and interval.

## Time and freshness

Intervals are half-open `[start, end)` and expressed as ISO-8601 instants with timezone offsets at the API boundary. Convert to UTC for storage/query. Render in the venue timezone. Daylight-saving transitions must not be modelled as fixed 24-hour local days. Each source adapter declares its own freshness threshold; a dashboard refresh time alone does not make old source data current.

## Failure behavior

- Authentication failure: 401.
- Authenticated but unauthorized: 403 with no source-existence detail.
- Invalid interval/filter: 400.
- Source unavailable: return an explicit `unavailable` metric envelope where partial dashboard rendering is safe; do not fabricate values.
- Unexpected server failure: generic error response and correlation ID; no SQL, secrets, or record details.

## Required focused tests before route exposure

- Cross-venue principal cannot read another venue's aggregate (including by tampering with any venue parameter).
- Manager-only authorization; staff self-service principal cannot read manager aggregates.
- Successful empty interval returns `empty` with value 0; missing adapter returns `unavailable` with null value.
- Order value is never labelled captured revenue; captured revenue remains unavailable with mock payments.
- Clock-in count excludes scheduled-only staff.
- Daylight-saving boundary and half-open interval tests.
- No employee identifiers or health/absence fields in response or logs.
- Stale source carries original `source_as_of` and is not labelled live.
- Invalid/oversized intervals are rejected.

## Release boundary

This contract is not evidence that these gates or a protected HTTP API currently exist. Keep the read model offline/framework-neutral until the Python authentication, RBAC, venue isolation, CSRF/session protections, secret hygiene, route tests, and source adapters have been inspected and verified. Do not deploy a public backend or connect real venue data on the strength of this document.
