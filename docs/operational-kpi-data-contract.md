# Operational KPI data contract (increment: metric provenance and privacy)

Status: design contract for the existing framework-neutral `horeca_ops` KPI slice. This document does not claim that live adapters, an HTTP endpoint, or authenticated dashboard reads exist.

## Scope

Define how the manager dashboard may present operational measures without inventing values or confusing scheduled work with actual attendance. Use synthetic fixtures only until venue authorization and data-protection gates are verified.

## Required value envelope

Every metric result must carry:
- `value`: a non-negative integer/decimal only when a source observation supports it; otherwise null.
- `availability`: one of `available`, `unavailable`, `forbidden`, `stale`, `loading`, or `empty`.
- `source`: stable source identifier and source kind (`synthetic` or `verified`); never label synthetic data as live.
- `observed_at`: source observation time in RFC 3339 with offset, not request time.
- `as_of`: latest event time included in an aggregate, when known.
- `currency`: ISO currency code for monetary values; use EUR for HORECA monetary aggregates.
- `definition_version`: versioned metric definition identifier.

A zero is valid only when the source was queried successfully for the requested venue and interval and returned no qualifying events. Missing tables, denied access, adapter errors, incomplete pagination, and unknown coverage must not be coerced to zero.

## Attendance and roster semantics

- `scheduled_count` is derived from published shift intervals overlapping the requested instant/window.
- `clocked_in_count` is derived only from valid, non-reversed clock-in events not yet paired with a clock-out under the attendance event rules.
- A scheduled shift never implies presence. Keep the two measures separate.
- A correction or reversal must preserve the original event and append its provenance; never rewrite history silently.
- Use the venue's configured IANA timezone for calendar buckets. Persist instants in UTC with original offset/context where needed; handle DST gaps/folds explicitly.
- Kiosk-only attendance remains the approved boundary; no mobile punch or continuous location tracking.

## Monetary and service measures

- Separate order value, captured payment value, refunds, and net settled value. Do not call order value revenue.
- Only publish sales/captured totals when a verified source and reconciliation status exist. Otherwise return `unavailable`, not zero.
- Kitchen tickets, accepted orders, occupied tables, and reservations require source-specific definitions and a coverage window. If those domains are not integrated, mark them unavailable.
- Aggregations must be venue-scoped at query time and must not expose staff-level earnings or HR absence details in manager operational KPIs.

## Privacy and authorization gates

1. Resolve venue identity from the authenticated server-side principal, never a caller-supplied venue identifier.
2. Authorize a manager capability for each metric family before querying its source.
3. Apply least-privilege aggregation: return counts and time buckets, not names or individual performance rankings.
4. Do not infer productivity, rank employees, or trigger discipline from aggregate measures.
5. Log access to sensitive aggregate families with actor, venue, metric definition, interval, and timestamp; do not log unnecessary personal data.
6. Retention and export must follow a documented venue policy and applicable GDPR obligations. No public endpoint until session, CSRF, authorization, tenant isolation, secret hygiene, and negative tests are verified.

## Freshness and failure behavior

A source adapter must report its coverage interval and last successful observation. Mark data stale when the caller's configured freshness threshold is exceeded; do not silently reuse stale data as current. Partial-source failure must preserve per-metric availability so one unavailable domain does not make unrelated metrics appear zero or live. A refresh request must not bypass authorization or source rate limits.

## Acceptance checks for a future implementation

- Successful empty query -> available zero.
- Missing/unconfigured source -> unavailable null.
- Permission denial -> forbidden null, with no cross-venue fallback.
- Old observation -> stale with original observed_at.
- Scheduled-only worker -> scheduled_count increments; clocked_in_count does not.
- Valid clock-in -> clocked_in_count increments independently of schedule.
- Caller-supplied venue mismatch -> ignored/rejected; server-derived venue remains authoritative.
- Order value is never serialized under a captured-revenue field.
- Synthetic source is visibly marked synthetic and never Live.

This contract is an implementation dependency, not evidence that these checks currently pass.
