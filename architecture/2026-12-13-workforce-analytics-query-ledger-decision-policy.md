# Workforce analytics query-ledger decision policy (2026-12-13)

Status: implementation contract for the privacy-ledger service; offline/synthetic stage only.

## Narrow scope

This policy covers repeated requests for aggregate workforce trend data. It does not apply to the separately authorised live "Who's Working Now" operational view, roster coordination, individual time records, or non-workforce KPIs. It introduces no retention duration and no claim of anonymisation.

## Canonical request identity

The service must derive a canonical request key from:
- authenticated actor ID and server-resolved venue ID;
- allow-listed metric key and aggregation dimensions;
- canonical period ID (not arbitrary client date boundaries);
- bucket granularity and privacy-policy version.

Normalize aliases before ledger lookup. Reject unknown dimensions, client-selected venue IDs, custom cohort thresholds, arbitrary date windows, and unsupported granularity before reading source rows. Do not put employee IDs or metric values in the ledger key.

## Decision sequence

1. Authenticate and authorize the analytics permission; resolve venue from trusted membership.
2. Validate the metric/dimension/period against server-owned allow-lists.
3. In a single transaction, load prior query decisions for this actor, venue and protected metric family.
4. If the exact canonical request was previously allowed under the same policy version, reuse the prior decision; do not spend a second allowance.
5. Reject a request whose period overlaps a previously disclosed period for the same protected metric family unless an explicitly reviewed canonical comparison pair permits it. Return `suppressed_overlap` with a null value, not zero.
6. Apply small-cell and complementary suppression before any result is serialized. Suppression is not overridden by a query allowance.
7. Persist only the decision metadata and policy version; never persist response values, employee rows, punch data, absence status or free-text filters.
8. Commit the decision before returning the aggregate. If ledger storage is unavailable, fail closed for workforce trend queries; do not silently bypass the control.

## Ledger record (minimum)

`decision_id`, `actor_id`, `venue_id`, `metric_family`, `canonical_period_id`, `granularity`, `policy_version`, `decision`, `decided_at`.

The ledger is privileged security metadata. Access is restricted to the privacy/security service and audited reviewers. It must not be exposed through manager dashboard APIs or exports. Do not copy raw query parameters or result payloads into audit events.

## State and response semantics

- `available`: canonical request passed policy and the source aggregate is trustworthy.
- `suppressed_small_cohort`: cohort below the reviewed floor; null value.
- `suppressed_complementary`: a companion cell/total is withheld to prevent subtraction; null value.
- `suppressed_overlap`: overlapping period could reveal a protected cell; null value.
- `unavailable`: source or ledger is unavailable; null value and no fallback to zero.

Operational staffing counts remain available only through the purpose-limited live staffing endpoint, which must not expose trend history or employee-level drill-through.

## Required transaction tests before implementation is enabled

- Concurrent identical requests produce one canonical decision and no duplicate disclosure accounting.
- Concurrent overlapping requests cannot both pass due to a check-then-insert race.
- A changed policy version is evaluated under the new policy, never silently inherited.
- An exact retry is idempotent and returns the same decision class.
- A denied overlap returns null and does not reveal the suppressed aggregate.
- Ledger outage fails closed for workforce trends but does not disable roster or live shift operations.
- Venue A and actor A ledger entries cannot affect venue B or actor B.
- No metric values, names, employee IDs, punch timestamps or absence fields appear in ledger rows.
- A request cannot lower the cohort floor or widen periods via query parameters.

## Dependencies and non-goals

Implementation requires a reviewed SQLite schema/transaction convention, authenticated principal integration, venue membership checks, canonical period definitions, policy-version governance and a venue-specific privacy review. Add the ledger's own approved retention schedule before persistence; do not infer a universal legal period. No public endpoint, real staff data, employee scoring, payroll action, external service, or deployment is authorised by this document.
