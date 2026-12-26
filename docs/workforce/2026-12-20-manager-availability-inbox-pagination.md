# 2026-12-20 — Manager availability inbox keyset pagination

**Milestone:** define deterministic, bounded continuation semantics for the manager-only pending availability inbox. This is a query-contract refinement, not a database or HTTP implementation.

## Query boundary

The caller must already have an authenticated principal, active membership, manager/owner/HR-manager role and the explicit `staff.availability.review` capability. Resolve the venue from that principal. The query service accepts no caller-supplied venue, staff ID, status, sort expression or SQL fragment.

Apply the venue predicate to the request table before joining the venue membership directory. Restrict rows to `status = 'pending'`. Project only request ID, staff display label, UTC interval, submission timestamp and current revision. Do not select contact details, notes, pay, absence/health fields or other HR attributes.

## Stable order and cursor

Use the total order:

```sql
ORDER BY submitted_at_utc ASC, request_id ASC
```

The opaque cursor represents the last emitted tuple `(submitted_at_utc, request_id)`, plus:
- resolved venue scope;
- fixed status filter (`pending`);
- sort-contract version (`availability-inbox-v1`);
- snapshot boundary (server-issued high-water mark);
- expiry and integrity protection.

The next-page predicate is lexicographic:

```sql
WHERE venue_id = :resolved_venue
  AND status = 'pending'
  AND submitted_at_utc <= :snapshot_high_water
  AND (
    submitted_at_utc > :last_submitted_at
    OR (submitted_at_utc = :last_submitted_at AND request_id > :last_request_id)
  )
ORDER BY submitted_at_utc ASC, request_id ASC
LIMIT :page_size_plus_one
```

The high-water mark is a server-generated immutable creation sequence or timestamp captured on page one. Prefer a monotonic persisted sequence over wall-clock time if the storage model provides one. A timestamp-only boundary must use a deterministic tie-breaker and must not pretend to provide a transactionally consistent snapshot when timestamps can be backdated or collide.

Fetch at most 101 rows for a maximum page size of 100; emit at most 100 and create a continuation cursor only when the extra row exists. Reject page sizes outside 1–100 rather than silently accepting unbounded reads.

## Fail-closed cursor validation

- Verify cursor integrity before interpreting any field.
- Reject expired cursors, unknown versions, malformed tuples, invalid timestamps and oversized tokens.
- Reject a cursor bound to another venue or filter; do not fall back to page one.
- Never trust cursor venue scope as authorization: compare it with the freshly resolved principal venue.
- Do not expose the signing secret or accept a client-selected signing algorithm.
- Cursor values are navigation state, not permission; reauthorize every page request.

## Concurrent changes

A request submitted after the high-water mark is excluded until refresh. A request accepted, declined or withdrawn between pages may disappear; the UI must tolerate a shorter page and refresh after a decision. A request that remains pending but changes revision may be returned with its current revision; the decision command must compare-and-swap that revision and return conflict if stale. This cursor is not a lock and does not reserve a roster slot.

For a true stable snapshot across pages, use a database-supported snapshot token or materialized result-set identifier with bounded lifetime and cleanup. Do not simulate snapshot isolation with a client timestamp. Until such storage semantics are verified, label the projection as best-effort pagination and require refresh on concurrent mutation.

## Focused acceptance checks

1. Equal submission timestamps paginate without duplicate or skipped IDs due to the request-ID tie-breaker.
2. Venue A cursor replayed by venue B is rejected, even where request IDs collide.
3. Altered, expired, unknown-version and oversized cursors fail closed.
4. Page size 0, negative, non-integer and greater than 100 is rejected.
5. A pending request created after the page-one boundary is not inserted into later pages.
6. A concurrently reviewed request is not represented as a current pending decision target; stale decision revision conflicts.
7. Query is read-only: no audit event, acknowledgement, notification, shift creation or status update.
8. Projection schema contains no contact, payroll, diagnosis, manager-private note or unrelated profile data.

## Verification and dependency

The repository currently has domain-level submission, withdrawal and manager decision functions in `backend/staff_availability.py`; persistence and atomicity remain caller responsibilities. The manager inbox projection is specified separately in `architecture/2026-12-20-manager-availability-review-inbox.md`. This file adds only the missing page-boundary and cursor semantics.

The current repository snapshot is remotely inspectable, but this run has no checked-out Python runtime. The latest release checkpoint records unresolved pytest collection/import-root failures. Therefore no executable change, automated test run, or endpoint is claimed. Before implementing pagination, repair and verify the test import root, inspect the actual persistence adapter, then implement the projection and cursor against its real transaction/snapshot capabilities.

Synthetic identities only. No external communications, deployment, paid service, or additional spend.
