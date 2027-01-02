# Operational analytics: privacy and provenance contract

**Status:** design contract only; no runtime implementation or live metrics are verified.
**Scope:** manager-facing operational statistics for HORECA issue #4, aligned with the December 2026 analytics/privacy milestone.
**Data policy:** synthetic fixtures only; €0 spend; no external telemetry, customer communications, payroll submission, or production data.

## 1. Metric envelope

Every metric returned to a manager must carry:

- `metric_key`: stable, versioned identifier (for example `orders.completed.count.v1`).
- `value`: numeric value, including explicit zero; never use zero to represent missing data.
- `unit`: count, EUR cents, seconds, or another declared unit.
- `period_start` and `period_end`: RFC 3339 timestamps with offset.
- `generated_at`: server-generated RFC 3339 timestamp with offset.
- `source_status`: one of `available`, `partial`, `unavailable`.
- `source_refs`: identifiers of the contributing source snapshots/events, not personal data.
- `definition_version`: immutable metric definition identifier.

If a source is absent, return `value: null`, `source_status: unavailable`, and a stable reason code. Partial coverage must be explicit and must not be presented as a complete venue-wide total. Never synthesize live-looking figures.

## 2. Metric boundaries

| Metric family | Permitted aggregation | Required caveat |
|---|---|---|
| Orders | Counts and value totals by venue and time bucket, from verified order states | Exclude drafts, voids and test fixtures unless explicitly labelled |
| Kitchen/bar | Ticket counts and elapsed-time distributions by station | Do not rank named workers or infer individual productivity |
| Tables | Occupancy/session counts and duration distributions | Occupancy requires an active seating session, not a reservation or planned assignment |
| Reservations | Booked, seated, cancelled and no-show counts by period | No guest names, contact details or free-text notes in analytics |
| Sales | Sum integer-cent settled/recorded amounts by currency and period | Payment status must be sourced; simulated payments are visibly labelled and never mixed with actual sales |
| Workforce coverage | Scheduled headcount and separately recorded on-duty count by station/time bucket | Schedule is not presence; presence requires a valid clock-in event |

Do not calculate wage, absence, health, lateness or disciplinary analytics in this operational dashboard contract. Those require a separately authorized HR domain and human review.

## 3. Time and consistency

- Store event instants in UTC and retain the venue IANA timezone for calendar grouping.
- Derive reporting buckets in the venue timezone; handle daylight-saving transitions using timezone-aware libraries, never fixed UTC offsets.
- Preserve source event time and ingestion time separately.
- A report must state its as-of/generated time and source watermark.
- Late-arriving or corrected events must trigger a new version/snapshot; do not silently rewrite a previously exported report.
- Money remains integer minor units with an explicit ISO currency; do not aggregate currencies without an explicit conversion source and rate timestamp.

## 4. Authorization and tenant isolation

- Resolve venue scope from the authenticated server-side principal and its current grants. Ignore or reject client-supplied venue identifiers as authority.
- Require an explicit manager/analytics permission for aggregate reads.
- Apply venue scope in every source query and aggregation, not only after loading records.
- Deny by default; test cross-venue IDs, missing grants, revoked sessions and attempts to widen date/site scope.
- Do not expose row-level staff or guest records through analytics endpoints. Where drill-down is necessary, require a separate permission and audit it.
- Do not place secrets, session tokens, personal identifiers or raw event payloads in logs.

## 5. Privacy and retention

- Prefer venue/time/station aggregates and minimum necessary dimensions.
- Suppress or coarsen small cohorts where a result could identify an individual; threshold policy must be approved and documented before production.
- Avoid individual performance scores, behavioural profiling, continuous tracking and automated employment decisions.
- Keep source operational records under their own retention policy; aggregate reports do not justify retaining source personal data indefinitely.
- Record access to sensitive report exports (principal, venue, report definition, period, timestamp, outcome) without copying report contents into the audit log.
- Provide a documented correction path for source-data errors; preserve provenance rather than silently editing history.

## 6. Failure semantics

Stable reason codes should include `SOURCE_NOT_CONFIGURED`, `SOURCE_STALE`, `PERMISSION_DENIED`, `PARTIAL_COVERAGE`, and `TIME_RANGE_INVALID`. A source outage must produce unavailable/partial status, never a fabricated zero. If any contributing source is partial, the aggregate must expose the affected metric and coverage limitation.

## 7. Minimum acceptance tests before implementation is exposed

1. An actual zero count is distinguishable from unavailable source data.
2. Missing order, kitchen, table, reservation or sales adapters return unavailable, not guessed values.
3. Scheduled workers and clocked-in workers are separate measures.
4. A reservation without a seating session does not increase table occupancy.
5. Cross-venue source records cannot enter an aggregate, including through mixed-ID queries.
6. A non-manager, revoked session and unauthenticated caller are denied.
7. Period boundaries across a Brussels daylight-saving transition group correctly.
8. Currency mismatch is rejected; EUR totals use integer cents.
9. Partial source coverage is visible and cannot be labelled complete.
10. No employee or guest names, contact data, diagnoses or free text appear in aggregate payloads or logs.

## 8. Implementation gate and dependencies

This document does not establish that the repository contains an authenticated Python HTTP application, manager RBAC, verified source adapters, or a functioning dashboard. Before implementing or exposing analytics, inspect and recover the actual Python source and tests; verify the weekly roster and operational KPI domain; then add authenticated, server-derived venue scoping and focused negative tests. The manager dashboard must display source status and generated time and must never claim real-time coverage without a verified source watermark.

**Deployment:** prohibited for this slice until authentication, authorization, CSRF, tenant isolation, secret hygiene and relevant tests are independently verified. Remain offline/local; no hosting or external service is authorized by this specification.
