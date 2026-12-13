# Analytics data provenance and privacy contract

Status: design contract for the synthetic-data development stage. This document does not certify that source adapters, authentication, or access controls are implemented.

## Scope

Manager operational analytics may aggregate only records already available to the application. The dashboard must not manufacture "live" values from missing tables, infer attendance from a roster, or turn a failed source read into a zero.

## Metric result envelope

Every metric response should carry:

- `metric_key`: stable, versioned identifier;
- `value`: numeric value only when the source is authoritative and complete for the requested interval; otherwise null;
- `state`: one of `available`, `partial`, `unavailable`, or `stale`;
- `unit`: explicit unit (for example `count`, `EUR_cent`, or `seconds`);
- `period_start` and `period_end`: timezone-aware ISO-8601 instants;
- `source_as_of`: timezone-aware instant at which the source data was observed;
- `source_key`: internal source identifier, never a customer-facing credential;
- `missing_reason`: bounded reason code when state is not `available`.

A genuine zero is represented as `value: 0, state: available`. Missing or failed data is represented as `value: null` with an appropriate non-available state. Partial aggregates must disclose their coverage and must not be presented as complete totals.

## Attendance and workforce privacy

- Scheduled shifts and actual clock-in/out events are separate source facts.
- A scheduled shift never establishes that a person is present.
- Aggregate coverage by station or role where possible; expose named staff only to an authorized manager with a defined operational need.
- Exclude diagnosis, free-text health details, inferred productivity scores, and continuous location/behaviour tracking.
- Absence reporting, where later introduced, should store only the minimum status/date information and keep privileged HR details outside general operational analytics.

## Data minimization and retention

- Query only the venue and time window authorized by the server-side identity context; never accept a client-supplied venue identifier as proof of access.
- Prefer aggregate counts and integer-cent monetary values over row-level staff/customer details.
- Do not copy raw operational events into analytics caches unless a documented retention period, access policy, and deletion path exist.
- Log access to sensitive named workforce views without logging session tokens or unnecessary personal data.
- Use synthetic records in development and tests.

## Freshness and failure semantics

- Each adapter defines its own freshness threshold; do not assume one global threshold for orders, reservations, tables, or workforce events.
- If the source timestamp is absent, do not claim freshness.
- On timeout, malformed data, authorization failure, or incomplete coverage, return an explicit non-available/partial state. Do not silently substitute zero or stale values.
- Preserve the source observation timestamp separately from the request/response timestamp.

## Release gates

Before any public endpoint or production dataset is enabled, verify authenticated session handling, server-derived venue isolation, route-level authorization, CSRF/origin defenses for browser mutations, secret hygiene, audit access controls, retention policy, and focused negative tests. Until then, keep adapters local/offline and use synthetic data only.

## Acceptance checks for future implementation

1. A source containing zero records yields an available zero only when the query completed successfully and coverage is known.
2. A missing adapter, timeout, or denied query yields null plus a non-available state.
3. Scheduled-only shifts produce zero actual-present staff, not scheduled headcount.
4. Partial source coverage is visibly marked partial and includes its observed interval.
5. Every timestamp includes an offset or UTC marker and is not silently interpreted in the browser's local timezone.
6. A query cannot widen its venue scope by changing request parameters.
7. General manager analytics never include diagnosis or inferred employee scoring fields.
