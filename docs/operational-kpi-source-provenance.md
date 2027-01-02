# Operational KPI source provenance contract

Status: implementation contract for the manager dashboard; not a claim that live
adapters or an authenticated HTTP endpoint exist.

## Scope

Each KPI must be derived only from its own verified venue-scoped source. The
aggregator's current shared `source` and `source_as_of` arguments are suitable
for a single synthetic snapshot, but must not be used to imply that unrelated
orders, attendance, kitchen, table, request, and captured-sales sources were
refreshed together in production.

## Per-metric envelope

A future adapter boundary should provide, independently for every metric:

- `value`: non-negative integer, or null when unavailable;
- `status`: `available`, `stale`, or `unavailable`;
- `source_id`: stable adapter identifier, never a secret;
- `as_of`: timezone-aware instant at which the source data was observed;
- `generated_at`: timezone-aware instant for the returned dashboard snapshot;
- `venue_id`: resolved by the authenticated server context, never trusted from
  a browser-supplied venue selector.

A missing source is null + unavailable, not zero. A verified empty result is
zero + available. Stale data retains its value and timestamp but is explicitly
marked stale. Future-dated source timestamps and naive datetimes are rejected.

## KPI semantics

- Actual staff present counts explicit, valid clock-in records only; scheduled
  shifts never imply attendance.
- Scheduled and upcoming shifts are separate counts.
- Accepted orders and open kitchen tickets count source records, not guessed
  throughput.
- Occupied tables count verified active seating sessions, not reservations.
- Captured sales are integer EUR cents from a verified capture/settlement source.
  Order value, authorization, tips, and captured revenue are not interchangeable.
- An absent adapter remains unavailable; the dashboard must not substitute
  synthetic values or zero.

## Security and integration gates

The eventual HTTP handler must require an authenticated manager session, derive
venue scope server-side, authorize each requested metric, and query only
venue-scoped repositories. Cross-venue negative tests are mandatory. No public
endpoint, polling client, or production data adapter is authorized by this
document. Synthetic fixtures remain the only permitted data until those gates
are independently verified.

## Next implementation dependency

Introduce a per-source snapshot input model and tests before wiring any live
orders, attendance, kitchen, tables, reservations, or captured-sales adapter.
Preserve the current framework-neutral pure aggregation function until the
authenticated Python HTTP boundary and repository contracts are verified.
