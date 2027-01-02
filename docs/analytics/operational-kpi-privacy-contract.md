# Operational analytics: privacy and provenance contract

Status: design contract for the synthetic-data manager dashboard. This document does not claim that a live API, authenticated dashboard, or production data source exists.

## Scope

Expose only venue-scoped operational aggregates that can be derived from verified source records. Keep staff-level detail out of management KPI responses unless a separately authorized workflow genuinely requires it. Do not rank, score, or infer individual employee productivity.

## Metric contract

Every metric response must carry: metric_key and schema version; venue_id resolved by authenticated server context (never trusted from a request parameter); timezone-aware period_start, period_end and generated_at; value only when a source is available and validated; status available, unavailable, or stale; source_as_of when known; and a machine-readable reason when unavailable.

An available value of zero is distinct from unavailable data. Missing source records must never be converted into zero or a fabricated “live” figure.

## Initial safe KPI definitions

| KPI | Definition | Required source | Privacy boundary |
|---|---|---|---|
| Orders completed | Count of orders in a terminal completed state during the period | Verified order events with event time | Aggregate only |
| Kitchen open tickets | Count of non-terminal kitchen tickets at snapshot time | KDS ticket state and update time | Aggregate only; no employee attribution |
| Tables occupied | Count of physical tables with an active seating session at snapshot time | Table inventory and active seating sessions | Venue aggregate |
| Reservations | Count by confirmed/cancelled/no-show state and service period | Reservation state history | Aggregate; avoid guest identifiers |
| Sales gross | Sum of verified order line totals and adjustments in integer EUR cents | Completed order ledger; explicit tax semantics | Aggregate only; exclude payment credentials |

A KPI is not implemented until its source, state semantics, timezone handling, tenant boundary, and reconciliation behavior are verified. If any dependency is absent, return unavailable with a reason.

## Access and isolation requirements

1. Authenticate the caller before resolving venue context.
2. Resolve the venue from server-side membership/role grants; reject client-supplied venue overrides.
3. Require an explicit manager analytics permission for aggregate dashboard reads.
4. Apply venue predicates in the trusted data-access layer, not only in route code.
5. Return no employee names, punch histories, absence reasons, health information, guest identifiers, or payment instrument data in aggregate KPI payloads.
6. Log access to analytics with actor, venue, time, requested period, and metric keys; do not log sensitive row-level payloads.
7. Bound requested date ranges and use explicit venue-local reporting boundaries converted to timezone-aware instants.

## Data quality and freshness

- Use event occurrence time for period attribution and ingestion/update time for freshness.
- Publish the source watermark for each metric.
- Mark stale or incomplete sources explicitly; do not silently combine mismatched periods.
- Define reconciliation against source ledgers before enabling sales or order KPIs.
- Preserve integer cents for money; do not use floating-point currency arithmetic.

## Retention and GDPR posture

Retain only aggregate and audit data required for a documented operational purpose and approved retention schedule. Prefer short-lived derived aggregates where detailed source records are not needed. Aggregation is not a guarantee of anonymisation: restrict small-cell breakdowns and avoid filters that expose an identifiable worker's activity. Provide transparent employee information for any underlying time-record processing and keep correction/appeal workflows separate from analytics.

## Release gates

This contract is not permission to expose an endpoint. Before any HTTP exposure, verify session authentication, manager authorization, server-derived tenant isolation, CSRF/origin protections for cookie-authenticated writes, throttling, secret hygiene, negative cross-tenant tests, and source-level metric tests. Until then, keep the slice offline/local with synthetic fixtures.

## Next implementation dependency

Inspect the actual Python domain modules and tests on develop; implement one KPI against a verified source, with an explicit unavailable path and tenant/RBAC tests. Do not add a route until the security gates above are met.