# Operational KPI read-boundary contract (2026-12-03)

Status: design-only increment. The current repository README describes a framework-neutral `horeca_ops` KPI slice and explicitly says it has no public HTTP endpoint; authenticated venue resolution, RBAC and live adapters remain release-gated. This document does not claim those gates are implemented.

## Scope

Define the minimum safe boundary for a future manager-only read endpoint for operational statistics. This is a prerequisite to exposing the existing aggregates, not a new HTTP route.

## Required request context

The HTTP adapter must obtain the authenticated principal from the established server-side session. It must derive the active venue from a server-controlled membership/context resolver; never accept `venue_id` as an authority-bearing query or body field. Reject absent, revoked, cross-venue or ambiguous membership context. Require an explicit manager capability for each requested metric family.

## Response contract

Every metric must carry:
- `value`: a non-negative integer/decimal only when a source actually supports the metric;
- `status`: one of `available`, `unavailable`, `stale`, `forbidden`, or `empty`;
- `unit` and `currency` where meaningful;
- `source_as_of`: source event watermark in RFC 3339 with offset, or null when unavailable;
- `computed_at`: server computation time in RFC 3339 with offset;
- `source_kind`: `verified` or `synthetic`.

Do not coerce unavailable, forbidden, stale, or missing source data to zero. Do not call order value captured revenue. Sales/revenue must remain unavailable until a verified capture/settlement source exists. Scheduled staff and actual clock-ins are separate measures; schedule alone never establishes presence.

## Query and isolation rules

- Resolve venue once from trusted request context and pass it explicitly to every repository query.
- Apply venue predicate inside the database query, not after fetching rows.
- Bound requested date ranges and allowed granularity; reject unsupported metric names and malformed timezone identifiers.
- Use venue timezone for bucket boundaries, retain offset-aware timestamps, and define weeks as Monday–Sunday.
- Return only aggregates; do not expose staff names, punch-level records, health/absence details, or raw order/customer data through KPI responses.
- Use parameterized SQL and read-only repository operations. No external provider calls or side effects.

## Failure semantics

- No source configured: `unavailable`, null value and null source watermark.
- Configured source with no events in range: `empty`, value 0 only if the source can prove a complete interval.
- Source watermark older than the documented freshness threshold: `stale`, retain watermark and do not label it live.
- Insufficient permission: deny the request; do not reveal whether another venue or metric exists.
- Partial source failure: preserve per-metric status; never synthesize missing values from neighboring metrics.

## Minimum acceptance tests before route exposure

1. Unauthenticated request is rejected.
2. Non-manager is denied without leaking aggregate existence.
3. Venue A manager cannot read Venue B aggregates, including by tampering with query parameters.
4. Repository queries receive the server-resolved venue identifier.
5. Empty complete interval differs from unavailable source.
6. Stale watermark is surfaced and never labeled live.
7. Order value is not mapped to captured revenue.
8. Scheduled shifts do not increase actual clocked-in count.
9. Cross-midnight and daylight-saving boundaries use venue-local calendar buckets while preserving offsets.
10. Partial adapter failure does not turn missing metrics into zero.
11. Response contains aggregates only and no employee-level or customer-level records.

## Release gate

No public endpoint, deployment, live polling, or real venue data until session authentication, CSRF/origin controls for cookie-authenticated writes, venue isolation, manager authorization, secret hygiene, focused negative tests and the actual framework/repository integration have been inspected and verified. Keep this slice offline/local and synthetic until then.

## Next dependency

Inspect the complete current `develop` source and tests, then map these invariants onto the existing `horeca_ops` implementation before adding any HTTP route. The repository code was not available through the current file-fetch/search interface during this increment, so no implementation or test execution is claimed.
