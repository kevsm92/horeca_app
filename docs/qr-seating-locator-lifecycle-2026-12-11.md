# 2026-12-11 — QR seating locator lifecycle (bounded design increment)

Status: contract only; no order-write route, public listener, guest session, or QR credential issuer is enabled.

## Scope

Define the server-owned lifecycle for the opaque QR locator that binds a diner browser to one active physical table/seating session. This is deliberately narrower than the existing menu read and general checkout security contracts: it covers locator issuance, rotation, revocation and resolution, not cart submission or payments.

## Data model

A venue-owned locator record contains:
- opaque locator ID;
- venue ID and physical table ID;
- seating-session ID;
- SHA-256 digest of a cryptographically random 256-bit token;
- state: `active`, `revoked`, or `expired`;
- server-issued UTC created/expiry timestamps;
- optional revocation timestamp and reason category;
- integer revision for compare-and-swap updates.

Persist only the digest, never the raw token. The QR encodes an application-controlled fixed route plus the opaque random token; it must not encode a venue ID, table number, price, role, or customer data. A QR token is a locator, not proof of identity, permission to submit orders, or a bearer grant to staff functionality.

## Lifecycle rules

1. Issue only from an authenticated, venue-authorized staff operation after the physical table has an active seating session. The server resolves venue, table and session; request fields cannot override them.
2. Enforce one active locator per active seating session. Re-issuing rotates the token and atomically revokes the previous digest.
3. Seating-session closure, table reassignment, or explicit manager revocation invalidates the locator transactionally. A locator must never follow a table into a later seating session.
4. Expiry is evaluated using trusted server UTC time. Client clocks and QR-embedded timestamps are never authoritative.
5. Resolution hashes the supplied token and performs a single venue-scoped lookup. Unknown, expired, revoked, malformed and cross-venue tokens return the same non-enumerating failure class.
6. Resolution returns only a short-lived internal reference to the active seating session. It does not disclose staff identities, reservation contact details, guest names, or other venue records.
7. Rate-limit token resolution using existing local infrastructure; never add a paid external dependency. Do not log raw tokens, full QR URLs or request bodies containing them.
8. Do not bind a diner to a guest identity from the QR. Multiple diners may view the same table menu, but any future order write requires a separate explicit session/authorization and idempotency design.

## Transaction and concurrency invariants

- Locator issuance/rotation and seating-session state change must share a transaction or an equivalent outbox-backed atomic workflow.
- Unique partial constraint: at most one active locator per seating-session ID.
- Compare-and-swap revision required for revoke/rotate operations.
- Concurrent rotations must leave exactly one active digest; stale writers fail with a conflict and cannot resurrect an older token.
- Closing a seating session and invalidating its locator must be atomic from the perspective of subsequent resolution.

## Focused test matrix required before route exposure

- issue denied without authenticated staff context or table/session authorization;
- request-supplied venue/table/session values cannot change server-resolved scope;
- raw token is absent from database rows, logs and audit payloads;
- malformed, unknown, expired and revoked tokens have indistinguishable external outcomes;
- rotation invalidates the old token immediately;
- a closed or reassigned seating session cannot resolve;
- cross-venue token swapping cannot reveal existence or session details;
- two concurrent rotations leave one active locator and a monotonic revision;
- token resolution cannot mutate menu, orders, stock, payments or table occupancy;
- only synthetic fixtures are used; no real diner communication or transaction path exists.

## Release boundary and dependencies

The accessible Python menu WSGI prototype has a server-side opaque menu-session resolver, but the repository README still describes the broader operational API as having no public HTTP endpoint and authentication/RBAC/venue resolution as release-gated. This QR locator contract does not establish those gates as satisfied. Before implementation or exposure, verify the authenticated Python application boundary, CSRF/origin policy for writes, capability checks, transaction support, table/session ownership constraints and the focused tests above.

Next increment: implement the token-digest store and transactional issue/rotate/revoke service against the verified SQLite transaction conventions, then test concurrency and seating-session closure. Keep all routes offline/unexposed until the release gates pass. Cart writes, order creation, payments and guest notifications remain out of scope.
