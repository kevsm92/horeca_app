# 2026-12-27 — Manager time-record correction inbox projection

Status: architecture increment only. This document does not claim an HTTP route, persistence, or UI implementation.

## Scope

Define a least-privilege manager read model for reviewing employee-submitted corrections to factual kiosk punch and break events. This is separate from the already delivered employee withdrawal transition and its withdrawn-request review guard. It does not decide, approve, reject, or modify any correction.

## Query contract

A future authenticated Python read operation may expose a venue-scoped pending-review page with:

- opaque request ID and positive request revision;
- employee display identifier limited to the manager's authorized venue roster;
- correction target kind (clock-in, clock-out, break-start, break-end);
- submitted-at instant in UTC plus the venue's IANA timezone identifier;
- workflow status (pending review or needs information);
- whether the employee has withdrawn the request (withdrawn requests are excluded from the actionable inbox);
- a minimal indication that a proposed time exists, without including free-text explanations in list rows.

The detail view, if separately authorized, may expose the employee's proposed time and explanation to a manager holding the explicit venue-scoped time-record correction-review grant. A generic manager or staff role is insufficient. No medical/absence data, diagnosis, payroll values, wage rates, unrelated profile fields, or raw kiosk secrets are in this projection.

## Stable pagination

Use keyset pagination ordered by (submitted_at_utc, request_id), with a fixed as_of upper bound captured on the first page. The opaque cursor must bind the venue, filter set, ordering, upper bound, and last tuple; reject malformed or tampered cursors. Do not use offset pagination over a changing pending queue. A withdrawn or decided item may disappear from later pages, but must never be silently represented as actionable. The client must refresh to see newly submitted items.

A page-size cap is server-enforced. Do not return an exact total count: it is not needed for the workflow and can create unnecessary cross-record inference. Empty, forbidden, and unavailable states must remain distinguishable to an authorized caller without revealing foreign-venue record existence.

## Read and privacy invariants

1. Venue identity is derived from the authenticated server-side principal, never from query parameters or request JSON.
2. Each request is re-authorized against the current venue-scoped correction-review grant.
3. Only pending-review and needs-information requests are actionable; withdrawn, approved, and rejected records are not returned as pending.
4. The list response is an explicit field allowlist, not model serialization.
5. The manager must not review their own request; exclude it from the actionable projection and enforce the same rule again on the decision command.
6. Cursor replay is read-only and cannot cause a state transition.
7. Sort order is deterministic for equal timestamps using the opaque request ID.
8. The projection is a view over the canonical request store, not a second source of truth.
9. No notification, payroll, attendance rewrite, wage adjustment, penalty, or disciplinary side effect is emitted.
10. Access events record manager, venue, query scope, and timestamp without copying employee explanations into general logs.

## Acceptance tests required before implementation

- A manager with the explicit grant sees only their own venue's actionable requests.
- A manager without the grant is denied, even if they have a general manager role.
- A request from another venue cannot be discovered by ID, filter, or cursor.
- A manager's own correction request is not actionable in their inbox.
- Withdrawn, approved, and rejected requests are excluded; needs-information remains visible but is not mislabeled as pending approval.
- Two requests with the same submitted-at instant paginate deterministically without duplicates or omissions.
- A cursor bound to another venue, filter, ordering, or upper bound is rejected.
- Tampered, expired (if expiry is adopted), or malformed cursors fail closed.
- The response contains no explanation text, health/absence data, wage/payroll data, or unrelated profile fields.
- Reading the inbox does not alter a request revision or create a decision/audit transition.
- Concurrent state changes between pages never make a withdrawn item actionable; refresh reflects the current canonical state.

## Dependencies and limitations

Before implementing this projection, inspect the canonical correction-request persistence and transaction model on the current develop head. The GitHub tree and recent commit history are reachable, but this run could not retrieve the referenced correction implementation and test blobs through the available file-read interface. Therefore no Python source was changed and no tests are claimed. Implement only after confirming the actual request schema, cursor-signing/key-management facility, authenticated principal shape, and repository test command. Keep the read path offline/private until authenticated sessions, CSRF, venue isolation, and explicit RBAC are verified.

Synthetic records only. €0 spend. No external communications, payroll effects, public endpoint, payment activation, deployment, or real employee data.
