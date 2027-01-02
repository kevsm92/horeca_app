# Tables hardening — concurrency coverage note

Date: 2026-12-05
Scope: static review of the current `develop` table-domain source and its focused tests.
Data: synthetic only. This note does not authorize an HTTP/API exposure.

## Verified safeguards in source

- `tables_foundation.py` defines a venue/table composite primary key and a composite foreign key from seating sessions to physical tables.
- A partial unique index permits at most one active seating session per venue/table.
- Insert and update triggers reject active guest counts above the physical capacity.
- A capacity-update trigger rejects shrinking a table below its active guest count.
- Seating identity is immutable; closed sessions cannot be updated; sessions cannot be deleted.
- `tables_occupancy.py` scopes reads by venue and fails closed on orphan sessions, duplicate active rows, invalid capacities, or invalid guest counts.
- `tables_capacity.py` validates integer seat counts and performs a venue-scoped update.

## Existing focused regression coverage

- `test_tables_concurrency.py`: two sessions racing for one table produce exactly one winner; independent tables and venues can seat concurrently.
- `test_tables_capacity.py`: occupied-table shrink rejection, cross-venue isolation, missing-table rejection, and invalid capacity inputs.
- `test_tables_occupancy.py`: venue isolation, closed-session availability, orphan/over-capacity/zero-guest/invalid-capacity fail-closed behavior, and duplicate-active detection.

## Additional two-connection race coverage

The seat-versus-capacity-shrink gap is now covered by `backend/test_sqlite_seat_capacity_race.py`; the deactivation and replacement-seat/close interleavings are covered by `backend/test_sqlite_seat_deactivation_race.py` and `backend/test_sqlite_seat_close_race.py`.

A further occupied-close-versus-deactivation regression was added in `backend/test_sqlite_close_deactivation_race.py`. It starts with an active session and races closing it against disabling the physical table. Valid serial orders are:
- close commits first, then deactivation commits; or
- deactivation is rejected by the occupancy trigger, then close commits and the table remains active.

The postcondition is always a closed session and zero active sessions; a deactivated table must never retain active occupancy. This supplements, rather than replaces, the other seat/deactivation and seat/close tests.

The race test uses independent SQLite connections, `BEGIN IMMEDIATE`, a barrier, bounded joins and the checked-in reference DDL. It is an offline regression, not evidence of HTTP authorization or production deployment readiness.

## Release boundary

This prototype remains offline. These domain functions explicitly leave venue authorization to their caller; there is no verified authenticated HTTP boundary in this slice. Do not expose table operations publicly until authentication, server-derived venue scope, RBAC, CSRF/origin controls, and route-level negative tests are verified. No production data, payments, external services, or deployment were used.
