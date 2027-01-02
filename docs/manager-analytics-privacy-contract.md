# Manager analytics: privacy and provenance contract

Status: design constraint for the existing framework-neutral `horeca_ops` aggregate. This document does not claim an authenticated HTTP endpoint or live source adapter exists.

## Allowed dashboard output

The operational overview is an aggregate-only management view. Its metric payload may contain:
- metric key and integer count/value (sales remain integer EUR cents);
- status: `available`, `stale`, or `unavailable`;
- source identifier and source-as-of timestamp;
- response generation timestamp and venue-local display timezone supplied by the authorized application layer.

It must not contain worker names, staff IDs, punch event IDs, individual schedules, customer identifiers, order-line detail, free-text absence reasons, or health information. The existing `actual_clocked_in_staff` aggregate is a count of explicit clock-in records; scheduled shifts must never be used as a proxy for presence.

## Trust and authorization boundary

1. Resolve the venue from the authenticated server-side principal. A client-supplied venue identifier is a filter at most, never an authorization input.
2. Require an explicit manager/owner permission for the overview. Deny by default; do not expose the framework-neutral aggregator as a route.
3. Query each source using the resolved venue scope and aggregate in the Python service. Do not fetch cross-venue rows and filter them in the browser.
4. Return only the allowlisted aggregate fields above. Do not serialize ORM rows, source records, or dataclass internals wholesale.
5. Log access and administrative changes using the platform audit mechanism, without copying sensitive source payloads into logs.

## Metric semantics

- `0 / available` means the source was queried successfully and the measured count/value is zero.
- `null / unavailable` means no trustworthy source value was available. It must not be rendered as zero.
- `value / stale` means a source value exists but its timestamp exceeds the configured freshness threshold. Preserve its timestamp and visibly mark it stale.
- `captured_sales_cents` means captured/settled revenue only when the upstream source proves capture. Accepted order value, tips pending settlement, refunds, and voids must not be relabelled as captured sales.
- Every timestamp must be timezone-aware. The application layer must render it in the venue's configured timezone while retaining the source timestamp/offset.
- Missing source adapters remain unavailable; synthetic fixtures must be labelled synthetic and never represented as live venue activity.

## Retention and presentation

Dashboard aggregates are transient operational views, not a new employee performance history. Do not persist per-person presence histories for analytics. Any cached aggregate must be venue-scoped, short-lived, invalidated on relevant source changes, and contain no individual-level data. Do not rank, score, discipline, or infer productivity from these metrics. Provide textual status labels and an equivalent tabular representation for charts.

## Release gates still outstanding

Before an HTTP route or React live integration is enabled, verify authenticated sessions, manager RBAC, server-derived tenant isolation, CSRF/origin protections for state-changing routes, secret hygiene, negative cross-tenant tests, and source-level semantics for each metric. The current aggregate module is framework-neutral and is not itself a security boundary. No deployment, real staff/customer data, external notifications, payment activation, or additional spend is authorized by this design.
