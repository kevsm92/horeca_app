# Station availability projection — implementation increment (2026-12-30)

## Delivered scope

Adds a pure, additive station availability projection in horeca_ops/station_availability.py. It preserves the existing station coverage contract and distinguishes scheduled staff, clocked-in staff, staff on an open break, available staff, and break-source completeness.

The existing ShiftCoverageRecord gains an optional shift_id field so the projection can bind a break state to the exact shift without breaking existing constructors. When a complete break snapshot is supplied, a clocked-in record without shift identity is rejected.

## Fail-closed semantics

- A null break-state iterable means missing/unavailable source; availability is null for stations with clocked-in staff.
- An empty iterable means the source was successfully replayed and contained no break events.
- Break state is keyed by venue, staff, and exact shift ID.
- Conflicting states fail closed.
- Duplicate staff rows are deduplicated per station.
- Existing scheduled/present field meanings are unchanged.
- No staff-level break details are returned.

## Verification

Focused tests are in tests/test_station_availability.py. The repository Python GitHub Actions workflow runs the full pytest suite on pushes to develop. This commit is intended to be verified by that workflow; no local test result is claimed.

## Boundaries

Synthetic identifiers only. No HTTP exposure, mobile punches, real staff data, employee scoring, automatic discipline, external services, deployment, or paid dependency.
