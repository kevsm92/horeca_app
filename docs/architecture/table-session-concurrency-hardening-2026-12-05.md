# Table-session concurrency hardening — 2026-12-05

Status: implementation contract and focused test plan; not a claim that a server-side table API exists.

## Verified baseline

The current `develop` branch contains `frontend/src/tableRules.js`. Its pure rules reject invalid physical capacities, negative/non-integer guest counts, over-capacity guest counts, missing tables, and order submission before guests are seated. The rules operate on caller-provided arrays and do not provide persistence, transactions, tenant authorization, or concurrency control.

No server-side table domain file was found at the checked candidate paths during this increment. Therefore this deliverable specifies the backend acceptance contract only; it does not invent an API or claim a race-safe implementation.

## Required invariants for the eventual Python persistence boundary

1. **Venue ownership:** resolve venue from the authenticated principal's server-side membership. Never accept a client-supplied venue identifier as authority. Every table, seating session, assignment and order lookup must be scoped to that resolved venue.
2. **Physical inventory:** a table references a venue-owned physical inventory record. Seat capacity is a positive integer sourced from that record, not from editable floor-plan dimensions or client payloads.
3. **Single active assignment:** a physical table may have at most one active seating session. Enforce this in the database (for example, a partial unique index over active assignments) as well as in domain validation.
4. **Capacity:** active seated guest count must be an integer in the inclusive range 1..physical seat capacity. Any future seat-count change must be rejected when it would fall below active seated occupancy.
5. **Atomic transition:** assignment, occupancy transition and audit event are one database transaction. A failed write must leave all three unchanged.
6. **Optimistic concurrency:** mutation carries an expected table/session revision. Update uses a conditional write against that revision; stale revisions return a conflict and never silently overwrite a concurrent change.
7. **Idempotency:** retryable assignment commands carry a scoped idempotency key and request fingerprint. A repeated key with the same request returns the original result; reuse with a different request is rejected.
8. **Order linkage:** order-to-table linkage must reference an active seating session in the same venue. Closing or changing a session must not rewrite historical order ownership.
9. **Money integrity:** any table running total is derived from verified order lines in integer minor units (EUR cents); do not store floating-point totals or infer captured revenue from order value.
10. **Auditability:** record actor, server timestamp, venue, operation, affected identifiers and before/after revision. Do not record secrets or unnecessary guest personal data.

## Focused transaction test matrix

| Scenario | Expected result |
|---|---|
| Two concurrent requests seat the same free table | Exactly one succeeds; the other receives a conflict; one active session exists |
| Same idempotency key and identical request retried | Original result returned; no duplicate session or audit transition |
| Same idempotency key reused with changed guest count/table | Rejected as key reuse |
| Two concurrent assignments to different tables in one venue | Both may succeed without lost updates |
| Client supplies another venue's table ID | Not found/forbidden without revealing cross-venue data |
| Guest count exceeds physical seats | Rejected; no writes |
| Physical seat inventory reduced below active occupancy | Rejected; no writes |
| Stale expected revision | Conflict; current state remains intact |
| Transaction fails after tentative assignment | Assignment, occupancy and audit event all roll back |
| Order references inactive or cross-venue session | Rejected |
| Zero-value, fractional or floating-point money input | Rejected at the relevant money boundary |

## Integration boundary

Keep this work in the Python domain/API layer when implementation resumes. Do not add a Node server, public endpoint, real guest data, or production writes. A future endpoint must pass authentication, server-derived venue resolution, capability authorization, CSRF/origin protection for cookie sessions, secret hygiene and negative cross-tenant tests before exposure.

## Remaining work

- Locate and verify the actual Python table persistence module and its transaction/test harness.
- Implement the active-session uniqueness constraint and conditional revision update in that existing storage layer.
- Add deterministic two-connection SQLite race tests and rollback/idempotency tests.
- Verify API authorization only after an authenticated Python HTTP boundary is present.

## Verification record

This increment was checked against the live `develop` branch file `frontend/src/tableRules.js` and the approved role/time architecture. No executable backend change or automated test run is claimed in this document-only increment.
