# Operational analytics data contract (2026-12-07)

Status: design contract for the manager dashboard; not a claim that live adapters or an authenticated endpoint exist.

## Scope

This contract supports the operational-statistics work tracked in issue #4. It does not create new UI, expose an HTTP endpoint, or turn browser/demo fixtures into live measurements. The current repository README describes the Python-side KPI slice as framework-neutral and explicitly says authentication, RBAC, venue resolution and live source adapters remain release-gated.

## Required envelope

Every metric observation must carry:

- `metric_key`: stable, versioned identifier;
- `value`: non-negative integer/decimal only when the source has a verified observation (money in integer EUR cents);
- `availability`: one of `available`, `unavailable`, `forbidden`, `stale`, `mock`, or `empty`;
- `unit` and `currency` where applicable;
- `venue_id`: resolved by trusted server context, never accepted as an authorization selector from the browser;
- `window_start`, `window_end`, `observed_at`, `source_updated_at`: timezone-aware timestamps;
- `source`: registered adapter identifier and schema version;
- `freshness_seconds`: derived from source timestamps, not client clock;
- `quality_notes`: bounded machine-readable reason codes, never free-form guest or employee details.

An unavailable observation has `value: null`; it must never be serialized as zero. A zero is valid only when a successful, authorized source query establishes zero for the complete requested window. Mock data must remain explicitly marked `mock` and cannot be labelled live.

## Metric semantics

| Metric | Definition / safeguard |
|---|---|
| Staff present | Count of distinct active kiosk clock-in records with no subsequent clock-out, at the observation instant. Never infer from scheduled shifts. |
| Scheduled staff | Distinct staff with published shifts overlapping the requested interval. Keep separate from actual presence. |
| Upcoming shifts | Published shifts whose start is after the observation instant and within the requested window. |
| Accepted orders | Count of accepted order records from an authorized order source; exclude drafts and browser-only demo state. |
| Open kitchen tickets | Count of tickets in explicitly configured open states; report missing KDS source as unavailable. |
| Occupied tables | Count of active seating sessions, not reservations or table assignments alone. |
| Sales / revenue | Keep order value, captured payments and recognized revenue as separate measures. Do not infer captured revenue from order totals. |

## Privacy and authorization

- Require authenticated manager authorization and server-derived venue scope before reading any metric source.
- Apply venue scoping inside each source query, not as post-query filtering.
- Aggregate staff attendance; dashboard responses must not expose individual punch histories or absence/health information.
- Do not create individual productivity rankings, behavioural profiles, or automated employment decisions.
- Minimize retention of derived snapshots; retain only what is needed for an explicitly approved operational purpose and document the retention rule before persistence.
- Log access to sensitive aggregates with actor, venue, metric keys, time window and outcome; do not log raw employee or guest payloads.
- Treat cross-venue access, missing authentication, and unauthorized roles as deny-by-default conditions.

## Failure and freshness behavior

- Missing adapter, timeout, malformed source data, authorization denial and incomplete coverage must produce distinct availability/reason states.
- Do not cache across venue boundaries. Cache keys, if later introduced, must include resolved venue, metric, window and schema version.
- Show source timestamp and freshness with every value. Stale data remains stale; it is not silently refreshed or presented as current.
- Partial source coverage must be represented explicitly and must not be summed into a complete venue KPI.
- Use bounded time windows and server-side limits to prevent expensive unbounded scans.

## Acceptance checks for the eventual API slice

1. Unauthenticated and non-manager requests are denied before source access.
2. A manager cannot select another venue by changing query parameters or headers.
3. Scheduled shifts never increment the present-staff metric without an active clock-in.
4. A successful zero and an unavailable source produce different responses.
5. Order value, captured payments and revenue remain separate; money is integer cents.
6. All timestamps include an offset or UTC marker and use the venue's configured timezone for bucket boundaries.
7. Stale, partial, mock and forbidden observations remain distinguishable in contract tests.
8. No employee-level punch, diagnosis, pay or disciplinary fields appear in dashboard payloads.

## Release boundary

This document is a schema/semantics prerequisite only. Do not expose a public endpoint or connect production data until session authentication, CSRF protections for cookie-authenticated writes, route authorization, server-derived tenant isolation, secret hygiene, source-level tenant filtering and relevant negative tests are verified. No paid services, external accounts, real customer/staff data or live integrations are permitted for this increment.
