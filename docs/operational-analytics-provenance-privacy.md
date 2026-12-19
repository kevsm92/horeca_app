# Operational analytics: provenance and privacy contract

**Status:** design constraint; not evidence of a production-ready analytics endpoint.  
**Date:** 2026-12-13  
**Scope:** manager operational statistics and time-series reporting (issue #4).

## Purpose

Define the minimum trustworthy contract for operational reporting before adding more KPI sources or exposing analytics through an authenticated HTTP route. All examples and fixtures must remain synthetic.

## Required value semantics

Every metric must carry an explicit state; absence of source data must never be silently converted to zero.

| State | Meaning | Presentation rule |
|---|---|---|
| available | Authoritative source queried successfully; value may be zero | Show value and source timestamp |
| empty | Source is available but has no records in the interval | Show “No records”; do not imply a measured zero |
| unavailable | No verified source/adapter exists | Show unavailable, not zero |
| forbidden | Caller lacks permission | Do not return the value |
| stale | Source timestamp exceeds metric-specific freshness policy | Label stale and show timestamp |
| error | Query failed | Show an error state; do not reuse stale data as current |

A metric response should identify its stable metric key, unit, interval, venue timezone, state, optional value, source identifier, source event/aggregation watermark, and server-generated generated_at timestamp. generated_at is not the time the underlying business event occurred.

## Source and calculation rules

- Scheduled shifts and actual attendance are separate measures. Count a person as present only from a valid, venue-scoped clock-in event under the approved kiosk-only attendance model; a scheduled shift is not evidence of attendance.
- Order value, captured revenue, refunds, voids and net sales are distinct concepts. Do not label an order total as captured revenue.
- Kitchen ticket counts, occupied-table counts and reservation counts may be shown only when their respective authoritative domain source and status semantics are verified.
- A time-series bucket must use the venue's configured timezone and a documented half-open interval [start, end). Preserve the source event timestamp and define how late-arriving corrections affect prior buckets.
- Every aggregation must state its inclusion/exclusion policy (for example, cancelled orders and voided lines) and currency/unit. Monetary values use integer minor units internally.
- Missing adapters, partial failures and unsupported filters must be represented explicitly. Never fill gaps with synthetic-looking live values.

## Privacy and authorization constraints

- Resolve venue scope on the server from the authenticated principal. A client-supplied venue identifier is a filter request at most, never an authorization boundary.
- Authorize each metric family independently. Manager access to aggregated operational information does not imply access to privileged HR records, employee health information, contract rates or payroll data.
- Prefer counts and coarse operational aggregates over employee-level detail. Return employee identifiers only where the roster workflow has a defined manager need and authorization.
- Do not create individual productivity scores, behavioural profiles, inferred health data, automated disciplinary flags or penalty recommendations.
- Avoid exposing small-group aggregates where they could reveal a protected individual's information; apply a documented minimum cohort policy before any workforce analytics are enabled.
- Log access to sensitive roster/attendance views with actor, venue, purpose/context where appropriate, and timestamp. Do not log secrets or unnecessary personal data.
- Define retention and deletion for raw events separately from derived aggregates. Aggregates must not become a back door to indefinite retention of identifiable attendance histories.

## API boundary (not yet authorized for public exposure)

A future authenticated route may return only the metrics explicitly requested and authorized. It must require a valid authenticated session and manager permission; derive venue scope server-side; validate interval bounds, timezone and supported filters; apply per-metric source/freshness policies; return explicit state and provenance metadata; avoid leaking whether another venue or unauthorized employee record exists; and fail closed on authorization or tenant-resolution errors.

No public endpoint, deployment, external analytics service or live data connection is approved by this document.

## Focused acceptance checklist

- [ ] A genuine measured zero is distinguishable from no records and unavailable source.
- [ ] Scheduled staff never inflate actual-present counts.
- [ ] Stale and failed sources are not rendered as current values.
- [ ] Order value is never mislabeled as captured revenue.
- [ ] Venue scope comes from authenticated server context.
- [ ] Unauthorized metric families return no data.
- [ ] Workforce aggregates do not expose privileged HR or health information.
- [ ] All fixtures are fictional and all monetary values use integer cents.
- [ ] Metric definitions, interval semantics and source watermarks are documented per adapter.

## Implementation backlog

1. Recover and inspect the actual current Python operational KPI implementation and its tests on develop; this document alone does not verify its runtime behaviour.
2. Add focused tests for state semantics, timezone bucket boundaries, late corrections and per-metric authorization.
3. Add source adapters only after their domain event semantics are verified.
4. Integrate the React manager dashboard only against the authenticated, versioned Python contract.
5. Keep public deployment blocked until authentication, CSRF, venue isolation, authorization, secret hygiene and relevant tests are independently verified.
