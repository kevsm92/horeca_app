# Operational KPI provenance and privacy contract

Status: design contract; not an implemented or authenticated API. Synthetic data only.

## Scope

This contract governs manager-facing operational statistics assembled from orders,
kitchen tickets, tables, reservations, sales and workforce coverage. It does not
create a public endpoint, infer live values, or replace the weekly roster work
tracked separately under issue #4.

## Metric envelope

Every metric returned to a future manager dashboard must carry:

- `metric_key`: stable, versioned identifier;
- `value`: a number only when its source is verified; zero is a valid value;
- `availability`: exactly one of `available`, `unavailable`, `stale`,
  `partial`, or `not_configured`;
- `unit`: explicit unit (for example `count`, `EUR_cent`, `seconds`);
- `window_start` and `window_end`: ISO-8601 timestamps with offsets;
- `computed_at`: server-generated ISO-8601 timestamp;
- `source_as_of`: latest source-event timestamp actually included, or null;
- `source`: registered internal adapter identifier;
- `definition_version`: immutable metric definition version.

When availability is not `available`, value must be null. A measured zero must
remain distinguishable from missing, stale or unconfigured source data. Partial
aggregates must state which source families were omitted; they must not be
presented as complete totals.

## Time and aggregation rules

1. Store event instants in UTC and retain the venue IANA timezone for calendar
   grouping. Calculate local day/week boundaries using that timezone, including
   daylight-saving transitions.
2. Use event occurrence time for business windows and server receipt time only
   for ingestion diagnostics. Never substitute computation time for event time.
3. Exclude events with invalid timestamps and mark the result partial; do not
   silently coerce them into the current period.
4. Deduplicate by stable source event ID before aggregation. Corrections must be
   represented as explicit compensating events, not destructive history edits.
5. Money remains integer euro cents. A sales metric must declare whether it is
   gross, net, refunded, or collected; do not mix these definitions.

## Workforce privacy boundary

Manager aggregates may expose venue-level scheduled coverage and separately
verified clock-in counts. A scheduled shift is not evidence of presence. Do not
derive employee productivity scores, rank workers, expose absence reasons,
diagnoses, pay details, or individual break histories through operational KPIs.
Named roster and punch details require a separate manager authorization path;
aggregate access must not implicitly grant HR access.

## Authorization and tenant boundary

The future adapter must derive venue identity from an authenticated server-side
principal and active venue grant. Never accept a client-supplied venue ID as the
authorization source. Enforce manager capability checks before reading source
rows, scope every query by the authorized venue, and return no cross-venue
existence hints. This document does not authorize exposing an endpoint until
session security, CSRF/origin controls, RBAC and negative tenant-isolation tests
are implemented and verified.

## Failure semantics

- No source configured: `not_configured`, null value.
- Source request failed: `unavailable`, null value, safe error code only.
- Source age exceeds the metric-specific freshness policy: `stale`, null value.
- Only a subset of required sources succeeded: `partial`, null value unless
  the metric definition explicitly supports a labelled partial result.
- Complete verified source with no matching events: `available`, value zero.

Never manufacture demo/live-looking numbers to fill gaps. Synthetic demo data
must be visibly labelled synthetic at the data boundary.

## Minimum acceptance tests before implementation is exposed

- zero versus unavailable and stale are distinct;
- DST spring-forward and fall-back windows use venue-local boundaries;
- invalid timestamps make the result partial rather than silently shifting;
- duplicate source event IDs count once;
- refunded amounts cannot inflate collected-sales totals;
- scheduled staff never count as clocked-in;
- a manager from venue A cannot read venue B metrics;
- a non-manager cannot read manager aggregates;
- unavailable sources produce no fabricated values;
- aggregate endpoints do not serialize employee health, absence reason or pay.

## Dependencies / release gate

The current repository README describes a framework-neutral KPI slice and
explicitly says it has no public HTTP endpoint; authentication, RBAC, venue
resolution and live source adapters remain release-gated. Implement this
contract inside the verified Python domain/API once that source is available.
Keep the service offline until the complete security gate and focused tests pass.
