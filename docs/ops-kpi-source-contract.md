# Operational KPI source contract (2026-12-07)

Status: architecture increment only. The currently reachable `develop` README describes a framework-neutral `horeca_ops` KPI slice, but the implementation files and executable test harness were not retrievable in this run. This document does not claim that a route, adapter, or dashboard is implemented.

## Purpose

Define the next safe Python-side contract for manager operational statistics under issue #4. It is intentionally read-only: it must not create orders, punches, tickets, reservations, payments, or roster changes.

## Typed metric result

Every metric returned by a future authenticated service must carry:

- `key`: stable allow-listed metric identifier;
- `value`: non-negative integer/decimal, only when source data is verified (zero is a valid value);
- `status`: one of `available`, `unavailable`, `stale`, `forbidden`, `mock`;
- `unit` and `currency`: explicit where applicable; EUR amounts use integer cents;
- `source`: stable internal adapter identifier, never a user-supplied SQL/table name;
- `as_of`: timezone-aware ISO-8601 timestamp for the source snapshot;
- `observed_at`: timezone-aware ISO-8601 timestamp when the service read it;
- `reason_code`: bounded machine-readable explanation when no value is supplied.

Invariant: `value = 0` is permitted only with `status = available` and a successful, complete source query. For every other status, omit `value`; do not coerce missing, forbidden, stale, or mock data to zero. A mock value must never be labelled live.

## Initial metric allow-list

| Key | Definition | Source gate |
|---|---|---|
| `staff_clocked_in` | Distinct active staff with a verified open kiosk punch at snapshot time | Punch ledger + venue scope |
| `staff_scheduled_today` | Distinct staff with a published shift overlapping venue-local today | Published roster revision |
| `orders_accepted` | Orders in explicitly enumerated accepted/in-progress states | Verified order source and state mapping |
| `kitchen_tickets_open` | Non-terminal kitchen tickets | KDS source and terminal-state mapping |
| `tables_occupied` | Tables with an active seating session | Table/session source |
| `sales_captured_eur_cents` | Captured/settled payment amount only | Verified settlement ledger; order value is not revenue |

If a source does not exist or cannot be queried completely, return `unavailable` with no numeric value. Do not derive attendance from shifts, revenue from order totals, or occupancy from reservations.

## Security and consistency requirements

1. Authenticate the manager before resolving any metric.
2. Resolve `venue_id` from the authenticated server-side principal; ignore/reject client-supplied venue selectors.
3. Enforce a manager-read capability for every requested metric. Do not expose privileged HR absence or pay fields in this endpoint.
4. Execute each adapter with a parameterized venue predicate. Missing venue context is a hard failure, never an unscoped query.
5. Use one explicit snapshot boundary per response where the storage layer supports it. Return each source's own `as_of`; do not pretend independently sampled sources are simultaneous.
6. Bound metric keys, date range, result count and query time. No arbitrary SQL, table names, aggregation expressions or caller-defined filters.
7. Log access with principal, venue, metric keys, request ID and timestamp; do not log personal details or metric payloads unnecessarily.
8. Treat adapter errors as `unavailable` only when the failure is safely classified; authorization failures remain `forbidden`. Never leak SQL, stack traces or credentials.

## Suggested Python service boundary

`get_operational_snapshot(principal, requested_keys, now)`

- validates manager capability and server-derived venue;
- validates requested keys against the allow-list;
- calls typed read-only adapters;
- attaches source timestamps and status;
- returns a schema-versioned DTO.

The HTTP route must not be added until the actual framework, session middleware, CSRF policy, authorization hooks and tenant-scoped storage are inspected and tested. No public endpoint is authorized by this document.

## Focused acceptance tests for implementation

- available source with zero rows -> `available`, value 0;
- absent/unconfigured source -> `unavailable`, no value;
- stale source -> `stale`, no value;
- manager lacking capability -> `forbidden`, no value;
- scheduled but not punched employee is excluded from `staff_clocked_in`;
- client venue override cannot cross tenant boundary;
- unknown metric key and arbitrary filter are rejected;
- order gross/value is never substituted for captured revenue;
- naive timestamps and malformed currency units are rejected;
- adapter exceptions expose no internal error detail.

## Deferred dependencies

Retrieve the Python source and test harness from `develop`; verify the existing roster revision/publish implementation and source adapters; then implement this contract in the existing Python framework, add focused tenant/RBAC tests, and only afterwards expose it to the React client. This remains offline and synthetic-data-only. No payment, email, supplier, or external integration is invoked.
