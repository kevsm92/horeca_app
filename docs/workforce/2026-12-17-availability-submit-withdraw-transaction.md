# 2026-12-17 — Atomic availability submission and withdrawal

**Milestone:** define the persistence boundary for employee creation and withdrawal of availability requests.  
**Status:** architecture increment only. No storage adapter or HTTP route is enabled by this document.

## Context and non-goals

The domain functions in `backend/staff_availability.py` produce a pending request plus a submission event, and a revisioned withdrawn request plus an event. They are pure projections, not persistence. The existing manager decision transaction is specified separately in `docs/workforce/2026-12-17-availability-decision-transaction.md`.

An availability request is a roster preference/constraint, never a shift, attendance punch, statutory leave record, sickness record, or payroll instruction. Keep synthetic staff only. No notifications, health reasons, free-text reason fields, or disciplinary consequences.

## Submit transaction

The authenticated request handler must resolve the principal, staff mapping, and venue from trusted server context. Ignore or reject client-supplied tenant, actor, status, revision, and timestamps.

Within one database transaction and one connection:

1. Validate the domain projection and stable request/event identifiers.
2. Insert the request at revision 1 and status `pending`.
3. Insert exactly one append-only `submitted` event with the same venue/request/staff identity, server actor, server UTC occurrence time, and revision 1.
4. Enforce unique constraints on request ID and event ID; additionally enforce the idempotency key in a venue/principal-scoped idempotency record if the HTTP contract adopts one. Store a request fingerprint so reuse of a key with different content is a conflict, not a replay.
5. Commit request, event, and idempotency record together. Any insert/constraint/commit failure rolls back all three.

A retry with the same key and identical normalized payload returns the original request result without a second event. A retry with the same key but a different payload returns conflict. A request-ID collision without a matching idempotency record is not treated as success.

## Withdraw transaction

Resolve the request with both opaque request ID and server-resolved venue predicate. Require the authenticated employee's own staff mapping, current status `pending`, and exact positive `expected_revision`.

Use a conditional update equivalent to:

```sql
UPDATE availability_request
SET status = 'withdrawn',
    revision = revision + 1,
    updated_at = :server_utc_now
WHERE id = :request_id
  AND venue_id = :resolved_venue_id
  AND staff_id = :principal_staff_id
  AND status = 'pending'
  AND revision = :expected_revision;
```

Exactly one affected row is required before inserting the append-only withdrawal event. The event records the prior and new revision/status, authenticated actor, venue, request, and server-generated UTC timestamp. Both writes share the same transaction. Zero affected rows produces a non-disclosing not-found or conflict outcome and no event.

## Race and replay acceptance

- Concurrent identical submissions with one idempotency key create one request and one submission event.
- Same key with different normalized interval/payload returns conflict.
- If submission-event insertion fails, no request or idempotency record remains.
- Two withdrawals using the same revision: at most one succeeds and exactly one withdrawal event is committed.
- If withdrawal-event insertion fails, the request remains pending at its prior revision.
- A manager decision racing a withdrawal is serialized by the same row revision/status condition; only one terminal transition can commit.
- Cross-venue identifiers never reveal whether another venue's request exists.
- Employee A cannot submit or withdraw for employee B, even within the same venue.
- A withdrawn request cannot be revived; re-submission creates a new request ID and event chain.
- No transition creates a shift, punch, leave/sick record, wage change, external message, or payment.

## Implementation gate

Before implementing this transaction, resolve the exact-head pytest collection/import-root failure recorded by the latest workforce CI evidence. Then implement against the repository's verified SQLite connection/transaction conventions and add focused tests for rollback, idempotent replay, payload mismatch, duplicate event IDs, ownership, tenant isolation, and concurrent withdrawal. Until those tests run against the exact develop head, do not expose an HTTP endpoint or claim durable availability storage.

**Constraints:** €0 spend; no production staff data; no external communications; no deployment.
