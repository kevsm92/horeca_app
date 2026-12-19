# Operational KPI contract — incremental design (2026-12-11)

Status: design-only contract. The current repository README describes a framework-neutral `horeca_ops` KPI slice and explicitly says no public HTTP endpoint exists. No backend source tree, test harness, authenticated route, or venue-session implementation was discoverable on `develop` during this increment. This document does not claim those components exist.

## Scope of this increment

Define the next safe Python-side read-model contract for the manager dashboard. Do not implement or expose a route until the Python source, authentication/session boundary, role model, and venue resolver are present and inspected.

## Contract

A future authenticated manager-only endpoint may expose a versioned snapshot:

- `schema_version`: integer contract version.
- `venue_timezone`: IANA timezone resolved from the authenticated venue context, never supplied as an authority by the caller.
- `generated_at`: server-generated RFC 3339 timestamp with offset.
- `window`: explicit start/end instants and selected aggregation grain.
- `metrics`: named metric records, each with `state` (`available`, `unavailable`, `stale`, or `forbidden`), optional integer `value`, `unit`, `source`, `as_of`, and an optional non-sensitive reason code.

Metric semantics:

| Metric | Definition | Required source |
|---|---|---|
| `staff_clocked_in` | Count of distinct active, valid clock-in sessions at snapshot time | Verified punch/session records |
| `staff_scheduled` | Distinct staff with a published shift overlapping the snapshot instant | Published roster revision |
| `orders_accepted` | Count of accepted orders in the requested interval | Verified order lifecycle events |
| `kitchen_open_tickets` | Count of tickets in configured non-terminal states | KDS ticket state |
| `tables_occupied` | Count of physical tables with an active seating assignment | Table/seating domain |
| `sales_captured_cents` | Captured amount, not order value or authorization amount | Verified settlement ledger |

Never derive clocked-in presence from scheduled shifts. Never substitute zero for missing, forbidden, stale, or not-yet-integrated sources. Never label synthetic fixtures as live.

## Authorization and isolation requirements

1. Require an authenticated server-side session.
2. Resolve the venue exclusively from trusted session membership/context; ignore caller-supplied venue IDs for authorization.
3. Require an explicit manager/read permission for this venue.
4. Scope every underlying query by the resolved venue ID, including joins and subqueries.
5. Return no cross-venue existence hints. A foreign venue identifier supplied by a caller must not widen the result.
6. Apply a bounded maximum time window and allowlisted metric names/grains; reject arbitrary SQL, filters, or unbounded ranges.
7. Emit only aggregates. Exclude staff names, individual attendance histories, absence reasons, pay data, and other HR-sensitive fields.
8. Record a minimal access audit event without duplicating sensitive metric payloads.

## Time and freshness

Use timezone-aware UTC instants for storage and comparison. Include the venue IANA timezone for display and calendar boundaries. Every metric carries its own source timestamp; an aggregate's `generated_at` is not evidence that every source is current. Define stale thresholds per source and document them; do not silently coerce stale values to zero.

## Minimal acceptance tests before implementation

- Unauthenticated request is rejected.
- Authenticated non-manager is forbidden.
- Manager from venue A cannot read venue B, including by supplying venue B's identifier.
- A scheduled-but-not-clocked-in worker contributes to scheduled count only.
- An active punch without a published shift contributes to actual presence only, subject to valid punch rules.
- Missing source returns `unavailable`, not numeric zero.
- Stale source returns `stale` with its actual `as_of`.
- Captured sales excludes order totals, pending authorizations, and failed transactions.
- DST boundary and cross-midnight windows use venue-local calendar semantics without ambiguous naive timestamps.
- Empty but successfully queried source returns an explicit available zero.

## Deferred dependencies

- Recover and inspect the actual Python package, persistence layer, and test commands on `develop`.
- Verify staff/roster revision and punch domain invariants before aggregating.
- Verify order, KDS, table, and settlement sources independently; unsupported metrics remain unavailable.
- Implement the manager authorization and venue isolation tests before any route is exposed.
- Add React consumption only after a real authenticated Python contract is verified; this increment does not modify frontend code.

## Safety and cost

Synthetic data only. No public endpoint, deployment, external integration, payment activation, employee monitoring, customer communications, or paid service. This is not a compliance or payroll output.
