# Shift-swap decision idempotency and replay contract v1

**Status:** proposed domain/storage contract; not an HTTP endpoint or claim of implemented persistence.  
**Date:** 2026-12-31  
**Scope:** exactly-once effect semantics for an authenticated manager's approve/decline decision on a shift-swap request.

## Context and non-goals

The shift-swap request lifecycle, expiry predicate, venue-scope guard and station-role eligibility policy are separate increments. This document addresses the remaining retry/replay boundary when a decision is submitted more than once because of a client retry, duplicate delivery or concurrent manager action.

Use synthetic identifiers only. This contract does not send notifications, change payroll, create punches, expose an endpoint, or authorize mobile attendance. The kiosk-only HORECA Time boundary remains unchanged.

## Trusted inputs

The service must resolve these values from authenticated server-side context and persisted records, never trust client-supplied venue or actor identity:

- principal ID, active venue membership and required manager capability;
- request ID, current request status, request revision and venue;
- the referenced shift and its current revision/assignment state;
- the canonical decision (approve or decline);
- a client-generated idempotency key, scoped to this actor, venue and operation;
- a server-generated, timezone-aware decision instant.

The request and shift must be in the principal's resolved venue. Re-check the shift-swap venue guard and any station/role eligibility policy inside the same transaction that applies the roster mutation.

## Idempotency record

Persist an idempotency record with at least:

- `venue_id`, `actor_id`, operation name and opaque idempotency key;
- canonical request fingerprint (request ID, decision, expected request revision and expected shift/roster revision);
- outcome classification and the stable result reference;
- creation timestamp and an explicit retention/expiry policy.

Enforce a database uniqueness constraint over (`venue_id`, `actor_id`, operation, idempotency key). Do not rely on an in-process cache or a pre-insert lookup for uniqueness.

## Transaction and replay semantics

1. Authenticate and resolve venue membership/capability before accessing request data.
2. Begin one database transaction. Insert or claim the idempotency key under its unique constraint.
3. If the key already exists with the same canonical fingerprint, return the previously committed outcome without applying another roster change or appending another decision event.
4. If the key exists with a different fingerprint, reject with an idempotency-key-reuse conflict. Never reinterpret the first operation.
5. For a new key, lock or conditionally update the request and affected shift/roster rows. Require the exact expected revisions and a still-pending, unexpired request.
6. Re-check venue membership, participant consent, station-role eligibility, overlap/capacity constraints and the current roster invariants against trusted persisted state.
7. Apply the decision and roster mutation, increment relevant revisions, append exactly one immutable audit event, and finalize the idempotency outcome in the same transaction.
8. Commit. If the transaction rolls back, neither the decision nor its audit event nor a successful idempotency outcome may remain.
9. A distinct key submitted after another manager has already decided the request must receive a stale/already-decided conflict and must not mutate the roster. A retry using the original key returns the original result.

A declined request must never mutate the roster. An approved swap must atomically validate and exchange the exact assignments; it must not partially move one participant.

## Error and privacy behaviour

- Unauthenticated, inactive-membership, cross-venue and insufficient-capability cases fail closed without revealing whether another venue's request exists.
- Stale revisions, expired requests, ineligible station-role assignments and overlapping shifts produce explicit non-success outcomes; none are silently converted to approval.
- Do not expose staff details beyond the minimum needed by the authorized manager.
- Store no health information, inferred performance score or continuous location data.
- No external notification is part of this transaction. Any future notification must be a separate transactional-outbox consumer with its own deduplication and consent/legal review.
- Idempotency records must not be silently deleted during an ordinary request. Expiry/retention is a separately authorized, auditable maintenance operation.

## Focused acceptance tests

1. Same actor, venue, key and fingerprint replay the same result; request revision, shift assignments and audit count remain unchanged on replay.
2. Same key with a different request ID, decision or expected revision is rejected as key reuse.
3. Two concurrent approvals with different keys yield at most one successful decision and one roster mutation.
4. A manager retry after a successful approval returns the original result even though the request is no longer pending.
5. A decline leaves both participants' assignments unchanged and appends one decision event.
6. A forced failure after roster mutation but before audit/idempotency finalization rolls back all effects.
7. Cross-venue, inactive membership and missing capability attempts fail without leaking request existence.
8. Expired and stale-revision requests cannot be approved, including at the exact expiry boundary defined by the expiry predicate.
9. Station-role ineligibility and overlap checks are re-evaluated in the write transaction, not only in a preview.
10. Concurrent reuse of one idempotency key with differing payloads commits at most one fingerprint and returns a deterministic conflict for the other.

## Implementation boundary

This document is a design increment only. Before implementation, inspect the current develop storage/service conventions and add the unique index, transaction-level tests and manager decision operation in the existing Python domain. Keep the public HTTP/API layer gated on authenticated sessions, CSRF/origin protection, server-derived venue scope, authorization and secret hygiene. Do not merge based on this document alone.
