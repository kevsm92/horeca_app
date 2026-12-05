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

## Remaining hardening gap

The reviewed tests exercise seating-vs-seating concurrency and capacity-vs-existing-occupancy separately. They do not yet exercise a simultaneous **seat-versus-capacity-shrink** race against the same physical table. The database triggers and SQLite transaction boundaries are the intended invariant enforcement, but this interleaving should receive a deterministic two-connection regression test before treating the race as empirically covered.

Recommended test: coordinate two independent connections with a barrier; one attempts to seat a guest count that fits the original capacity while the other shrinks capacity below that count. Accept only serializable outcomes: either seating wins and shrink is rejected, or shrink wins and seating is rejected. After both operations, assert the stored capacity is at least the active guest count, with no duplicate active session. Use a temporary on-disk SQLite database and bounded thread joins, matching the existing concurrency test style.

## Release boundary

This prototype remains offline. These domain functions explicitly leave venue authorization to their caller; there is no verified authenticated HTTP boundary in this slice. Do not expose table operations publicly until authentication, server-derived venue scope, RBAC, CSRF/origin controls, and route-level negative tests are verified. No production data, payments, external services, or deployment were used.
