# Station staffing target draft rejection — 2026-12-31

## Scope

This increment adds a manager rejection outcome to the in-memory station-target revision lifecycle. It is a planning configuration workflow only: a rejection does not change headcount, roster assignments, attendance, or statutory/sector staffing requirements.

## Rejection contract

- Only an authenticated venue manager or owner may reject.
- Venue scope comes from the authenticated principal; the target set and revision are resolved inside that venue.
- Rejection names the exact latest revision and requires the expected current revision, a timezone-aware server timestamp, and a non-empty human reason.
- A missing cross-venue revision is indistinguishable from an unknown revision.
- An approved revision cannot be rejected. A rejected revision cannot subsequently be approved or rejected again.
- Rejection is append-only: the draft revision remains available for audit and a replacement must be authored as a new revision.
- The rejection event is appended to the same audit stream with actor, venue, target set, revision, timestamp and reason.
- Rejection does not alter any previously approved effective revision.

## Focused tests

Synthetic tests cover manager authorization, venue isolation, required reason, stale revision, duplicate rejection, rejection of an approved revision (guarded in the domain contract), prohibition on approving a rejected revision, and audit ordering/provenance.

## Delivery boundary

The ledger remains in-memory and is not an authenticated HTTP endpoint or durable SQLite store. This feature is not deployable as a production workflow until transactional persistence, server-derived session/venue authorization, concurrency handling, and route-level negative tests are implemented. No employee-level data or external notifications are involved.
