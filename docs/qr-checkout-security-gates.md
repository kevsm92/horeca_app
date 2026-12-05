# Customer QR checkout — security-gated implementation contract

Status: design-only prerequisite; no customer ordering endpoint is enabled.

## Release boundary

The diner-facing QR experience may browse a venue menu only after the Python API has an authenticated, server-derived venue context and authorization checks. Cart state is a client-side proposal until a separately authorized order-submission milestone. This increment does not create orders, charge guests, send notifications, or expose a public endpoint.

## Required trust boundaries

1. Resolve venue identity from the authenticated server-side session/device grant. Never accept a venue identifier from a query parameter, request body, QR payload, or client storage as authorization.
2. Treat a QR code as an opaque table/session locator, not a bearer credential. Validate it against a venue-owned, revocable server record; bind it to the authenticated venue context and an active seating session. Do not reveal whether another venue's token exists.
3. Keep menu reads read-only. Validate response fields and encode all displayed text; never trust QR content as HTML, a URL to fetch, a price, or an availability override.
4. For any future cart/order write: require explicit session authorization, CSRF protection for cookie-authenticated browser writes, origin validation, strict schema/size limits, idempotency key scoped to venue + session, transactional persistence, and server-side price/availability revalidation.
5. Apply least-privilege route authorization and tenant-scoped database predicates to every read/write. Fail closed on missing session, venue, seating session, or authorization.
6. Rate-limit token validation and write attempts without introducing a paid dependency. Avoid logging raw QR secrets or personal data.

## Cart and money contract

- Represent unit prices and totals as integer euro cents; reject floats and negative values.
- Recompute totals on the server from the current venue catalog. Client-submitted totals are display hints only.
- Keep allergens and menu descriptions informational and sourced from the venue catalog; do not infer allergen absence from missing metadata.
- Availability is explicit. Unknown or stale availability must not be presented as confirmed orderability.
- Do not implement payment capture, payment-provider setup, or real transaction paths. Payment remains a mock-only domain.

## Minimum focused test gates before enabling any route

- Unauthenticated request is rejected.
- Venue A session cannot read Venue B menu/table/session data, including by swapping identifiers.
- Invalid, expired, revoked, malformed, and cross-venue QR locators fail closed with non-enumerating responses.
- Read-only menu endpoint cannot mutate orders or inventory.
- CSRF and hostile-origin requests are rejected for cookie-authenticated writes.
- Duplicate future order submissions with the same scoped idempotency key cannot create duplicate orders.
- Concurrent writes cannot oversell unavailable items or attach an order to a closed seating session.
- Prices, totals, and serialization remain integer-cent exact.
- Secret scan and synthetic-data scan pass; no production data, credentials, or external service calls.

## Current verified repository limitation

The accessible `develop` README describes the operational KPI slice as framework-neutral and explicitly says it has no public HTTP endpoint; it also leaves authentication, RBAC, venue resolution, and live adapters release-gated. No Python HTTP application, authenticated QR/session API, or test suite was discoverable from the accessible repository files during this increment. Therefore implementation and endpoint exposure are blocked. This document is a prerequisite contract, not evidence that those gates pass.

## Next dependency

Recover and inspect the actual Python source and tests on `develop`; implement/verify the authenticated session and venue-resolution boundary first. Then add QR locator validation and read-only menu browsing. Only after the focused security tests pass should cart write plumbing be considered. Keep all fixtures fictional and all integrations offline.
