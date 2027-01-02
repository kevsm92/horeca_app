# Operational analytics privacy contract (2026-12-07)

Status: design contract for the synthetic-data development environment. This is not a claim that production analytics, authenticated HTTP routes, or live source adapters exist.

## Scope and trust boundary

Operational analytics are read-only aggregates for an already authenticated manager. The caller must not choose a venue identifier. The future HTTP adapter resolves the active venue from the server-side authenticated session, checks a manager-read capability, and passes that trusted venue scope into every repository query. A missing session is unauthenticated; an authenticated user without the capability is forbidden. Neither case may fall back to a default venue or a global aggregate.

The current framework-neutral KPI slice is not a public endpoint. Do not expose it until session authentication, CSRF protections for state-changing routes, authorization, tenant isolation, secret hygiene, and negative tests have been verified.

## Metric provenance and semantics

Every metric response should carry:
- `metric_key`, `value` (or null), `unit`, and `availability` (`available`, `unavailable`, `stale`, or `forbidden`);
- `source_kind` (`synthetic`, `verified_internal`, or `not_connected`);
- `as_of` as an ISO-8601 timestamp with an explicit offset, plus the venue timezone identifier;
- a short `reason` when unavailable or stale.

A numeric zero is valid only when a verified source was queried successfully and the measured result was zero. Missing tables, absent adapters, failed queries, authorization failures, and stale snapshots must never be converted to zero. Do not label synthetic values as live.

Attendance metrics count explicit, valid clock-in events for the venue and reporting instant. Scheduled shifts are a separate metric and must never imply presence. Do not infer lateness, productivity, employee quality, or disciplinary conclusions from aggregate operational data.

Sales value, order value, payment authorization, captured revenue, refunds, and settlement are distinct concepts. Do not report order value as captured revenue. Only expose revenue when a verified captured/settled payment source exists; current mock payment states are not revenue.

## Minimization and retention

Prefer counts and time-bucketed aggregates over employee-level rows. The manager overview does not need employee absence reasons, diagnoses, wage rates, personal contact details, or detailed punch histories. Any later employee-level roster or attendance view must use a separate narrowly scoped permission and return only fields needed for scheduling or attendance operations.

Do not persist analytics snapshots containing personal data by default. If caching is later introduced, document the purpose, fields, access policy, TTL, deletion behavior, and venue-scoped cache key. Logs must exclude session tokens, secrets, and unnecessary employee identifiers. Access logs should record actor, venue, capability, metric keys, request time, and outcome without copying the underlying personal data.

## Time and aggregation rules

Use the venue's configured IANA timezone to define calendar day/week boundaries; store event instants with timezone offsets or UTC instants and preserve the venue timezone used for grouping. Weekly reporting uses Monday through Sunday. Cross-midnight shifts belong to the shift's defined start date for roster display, while actual attendance events retain their own timestamps. Reject ambiguous naive timestamps at API boundaries.

## Failure behavior and tests required before exposure

- No caller-supplied venue override; cross-venue fixture data must not leak.
- Manager capability required; staff and anonymous callers are denied.
- Scheduled-only workers do not count as clocked in.
- A successfully queried empty source returns explicit zero; a missing/unavailable source returns null with a reason.
- Mock order value never populates captured revenue.
- Stale data is marked stale and carries its source timestamp.
- Time buckets respect venue timezone and Monday week start.
- Error responses reveal no SQL, file paths, tokens, or other tenant data.

## Release gate

This contract is documentation, not a security certification. Before enabling a route, implement and test the session, CSRF, venue resolution, capability checks, query parameterization, rate limits, audit behavior, and all negative cases. Keep the application local/offline until those gates and deployment cost constraints are independently verified.
