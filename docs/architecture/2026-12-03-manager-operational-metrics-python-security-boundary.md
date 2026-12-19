# Manager operational metrics — Python security boundary (2026-12-03)

## Scope

This increment adds the first Python HTTP-layer adapter for the manager operational-statistics contract already reserved by the React side.

The adapter is private WSGI only: it creates no listener, does not bind a port, and does not provide authentication, cookies, CSRF, CORS, or deployment configuration. Those controls remain host responsibilities and are deliberately injected rather than guessed.

## Security boundary

- Authentication is required before metrics are loaded.
- Only manager and owner roles may read the route.
- Venue scope comes from the trusted server session, never from a browser query/header.
- A metrics loader receives the trusted venue identifier and must return an OperationalStats object for that same venue.
- Cross-venue responses fail closed.
- Only GET is accepted.
- Unsupported query parameters and ranges are rejected.
- Responses are no-store and include X-Content-Type-Options: nosniff.
- Missing metrics remain explicit (status=unavailable, value=null) instead of being converted to zero.
- No live data, external integration, customer/staff production records, payment activation, or public deployment is introduced.

## Contract

GET /api/v1/manager/operational-metrics?range=day|week|month

The response contains a versioned envelope, server-derived venue identifier, venue timezone, generation timestamp, and the existing KPI metrics. Monetary values remain integer euro cents.

## Not a deployment approval

This module is not evidence that the repository has a complete production HTTP security stack. Before exposure, the host still needs verified secure sessions/cookie handling, CSRF/origin policy where applicable, session revocation, secret hygiene, rate limiting, dependency review, tenant authorization tests, and deployment safety verification.
