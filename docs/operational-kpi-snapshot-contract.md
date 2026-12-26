# Operational KPI snapshot contract (design increment)

Status: proposed contract; not an authenticated API and not a claim that live source adapters exist.
Date: 2026-12-07
Scope: manager dashboard analytics only. Synthetic data during development.

## Contract boundary

The current repository README describes a framework-neutral `horeca_ops` KPI slice and explicitly says it has no public HTTP endpoint. This document defines the next integration boundary without exposing it. An adapter may produce a snapshot only after the caller has been authenticated, authorized for the requested venue, and the venue has been resolved from trusted server-side identity—not from a caller-controlled venue identifier.

A snapshot is scoped to exactly one venue and one requested reporting window. Every metric carries its own source status and observation time; the snapshot timestamp is not a substitute for source freshness.

## Metric envelope

Each metric uses:
- `key`: stable allow-listed identifier;
- `value`: typed value only when status is `available` (zero is a valid value);
- `status`: `available | unavailable | stale | forbidden | mock | empty`;
- `unit`: explicit unit/currency where applicable;
- `observed_at`: source observation instant with UTC offset or UTC;
- `source`: internal adapter identifier, never a secret or raw connection string;
- `as_of`: reporting cutoff used by the calculation.

Do not encode unavailable, forbidden, stale, or mock as numeric zero. A missing source must remain visibly unavailable. A mock value must never be labelled live.

## Initial allow-list

| Key | Meaning | Required provenance |
| --- | --- | --- |
| `staff.clocked_in_count` | Distinct staff with a valid active kiosk punch at the cutoff | Punch event source; scheduled shifts do not count as presence |
| `staff.scheduled_count` | Staff with a published shift covering the cutoff | Published roster revision |
| `orders.accepted_count` | Accepted orders in the reporting window | Order state transition timestamps |
| `kitchen.open_ticket_count` | Tickets currently in an open kitchen state | KDS ticket state and update timestamp |
| `tables.occupied_count` | Tables occupied by an active seating session | Seating-session state |
| `reservations.confirmed_count` | Confirmed reservations in the reporting window | Reservation state and venue-local window |
| `sales.order_value_cents` | Value of accepted orders, integer cents | Order line/total snapshot and currency |
| `sales.captured_revenue_cents` | Captured amount only, integer cents | Verified payment capture ledger; otherwise unavailable |

Order value is not captured revenue. Refunds, voids, tips, tax and discounts must be separately defined before any net-revenue metric is introduced. Currency is explicit (EUR for the current synthetic venue); no floating-point money.

## Privacy and authorization rules

- Manager read permission is required; staff identities, names, rates, absence details and individual performance are excluded from aggregate KPI responses.
- Resolve tenant scope from authenticated server context and reject cross-venue selectors. Do not rely on UI filtering.
- Apply minimum necessary aggregation. Do not add small-group drill-down or employee ranking to this contract.
- No health/absence diagnosis, inferred productivity, disciplinary flag, or continuous location/activity tracking.
- Log access to the aggregate report with actor, venue, time, requested window and metric keys; do not log session secrets or personal payloads.
- Retention for derived snapshots must not exceed the underlying operational reporting purpose; prefer recomputation over storing duplicate personal data.

## Time and freshness

Use the venue's configured IANA timezone for calendar grouping, while storing event instants unambiguously. Windows are half-open `[start, end)`. Return the timezone and exact UTC boundaries used. Each adapter declares a freshness threshold; a source beyond it is `stale`, not silently current. A failed adapter yields `unavailable` with a safe reason code, not exception text or infrastructure details.

## Minimum acceptance tests before any route is enabled

1. A scheduled-only worker is never counted as clocked in.
2. A valid active kiosk punch is counted once, including duplicate event delivery.
3. Venue A manager cannot read Venue B metrics, even when changing query parameters.
4. A non-manager cannot read manager aggregates.
5. Missing capture ledger makes captured revenue unavailable, not zero and not equal to order value.
6. Explicit zero remains available with value 0.
7. Stale source status is preserved per metric.
8. Window boundaries and DST transitions use venue-local calendar semantics and unambiguous instants.
9. Responses contain no staff names, rates, absence reasons, secrets or raw event payloads.
10. Mock and synthetic metrics are conspicuously identified and cannot be labelled live.

## Release gate

This contract is documentation only. Do not add a public endpoint, deploy a backend, or claim GDPR/legal compliance from this design. Enablement requires verified session authentication, CSRF/origin controls for browser writes, manager RBAC, server-derived tenant isolation, secret hygiene, route-level negative tests, audit controls, and source-specific provenance tests. Keep all data synthetic and spending at €0 until those gates and separate approval are satisfied.
