# 2026-12-17 — Atomic availability-request decision transaction

**Milestone:** one bounded workforce-foundation increment: specify the persistence transaction for a manager's accept/decline decision.  
**Status:** implementation blocked by the repository's unresolved pytest collection/import-root failure; this is a design artifact, not an enabled workflow.

## Preconditions

Reuse the availability request contract in `docs/workforce/availability-request-contract.md`. This transaction assumes a request row already exists and its authenticated principal, venue membership, staff identity and manager permission have been resolved by trusted server code. Never accept venue, manager identity, decision timestamp or revision authority from the request body.

## Decision command

Input: opaque request ID, requested terminal decision (`approved` or `declined`), and positive `expected_revision`. A manager note is optional, bounded, and must not solicit health details or protected-characteristic information.

Within one database transaction:

1. Resolve the request using both its opaque ID and the server-resolved venue predicate. If no row is visible, return the application's non-enumerating not-found result.
2. Verify the manager's explicit roster-decision permission for that venue inside the same trusted request context. Do not rely on a frontend role check.
3. Require current status `pending`; terminal or withdrawn requests are not silently reopened.
4. Require stored revision = `expected_revision`. Otherwise return conflict without writing either the request or audit event.
5. Update status, increment revision exactly once, and set decision actor and server-generated UTC timestamp.
6. Insert exactly one append-only decision event containing event ID, venue ID, request ID, prior/new status, prior/new revision, actor principal ID, and server timestamp. Store only an optional approved note code; avoid free-text sensitive content.
7. Commit both writes together. Any constraint, audit insert or commit failure rolls back both.

Use a conditional update equivalent to:

```sql
UPDATE availability_request
SET status = :decision,
    revision = revision + 1,
    decision_by = :principal_id,
    decision_at = :server_utc_now
WHERE id = :request_id
  AND venue_id = :resolved_venue_id
  AND status = 'pending'
  AND revision = :expected_revision;
```

Exactly one affected row is required before appending the event. Zero affected rows is a conflict/not-found outcome; do not append an event. The request update and event insert must share the same transaction and connection.

## Race and integrity acceptance

- Two concurrent decisions using the same revision: at most one update affects one row; exactly one matching event is committed.
- If the event insert fails, the request remains pending at its prior revision.
- A retry after a successful decision cannot append a duplicate event or change the terminal decision.
- A manager from another venue cannot resolve or decide the request, even with a valid request ID.
- A staff principal cannot call the manager command without the explicit permission.
- A withdrawn request cannot be approved by a stale writer.
- Event actor, venue and timestamp are server-derived; request body attempts to override them are rejected or ignored.
- No decision creates a shift, punch, leave approval, payroll change, notification or disciplinary consequence.

## Verification gate and follow-up

The latest inspected `develop` head records pytest package-identity repair work, following an exact-head collection failure. Until focused collection succeeds against the actual source tree, do not claim these invariants are implemented or tested, and do not expose an HTTP route. Next executable increment: complete the minimal reversible test-package import repair, run the focused availability and workforce tests, then implement this transaction against the verified storage convention.

Synthetic identities only; €0 spend; no outbound communications or production data.
