# Python API security gate — 2026-12-09

## Decision

The inspected operational-statistics module is a framework-neutral domain function, not an HTTP security boundary. Its `venue_id` argument is validated for non-emptiness but is caller-supplied; the function itself does not authenticate a principal, derive a venue, or authorize a route. Do not expose it directly as a public endpoint.

The manager roster tests exercise an in-process `Principal` object and venue-separated SQLite reads/writes. Those tests are useful domain evidence, but they do not prove session authentication, request forgery protection, route authorization, or secure tenant resolution.

## Required request boundary

Implement only after selecting/confirming the existing Python HTTP framework and application factory:

1. Resolve the authenticated principal from a server-validated session; reject absent, expired, revoked or malformed sessions before domain access.
2. Resolve the active venue exclusively from trusted server-side membership/session context. Ignore or reject client-supplied `venue_id` for authorization purposes.
3. Require an explicit manager/owner permission for roster and operational-statistics routes. Return a consistent forbidden response for authenticated users lacking the grant.
4. Construct the domain principal and venue-scoped repository context on the server. Never accept role, manager flags, actor IDs or tenant identity from request JSON.
5. Apply CSRF protection to cookie-authenticated state-changing requests, validate browser Origin/Referer under a documented same-origin policy, and use secure session-cookie attributes appropriate to the deployment.
6. Ensure every database query and mutation is scoped by the server-resolved venue. Add negative tests proving that changing path, query, header or JSON venue identifiers cannot cross tenant boundaries.
7. Keep request/response schemas versioned and return only the minimum fields required by the caller. Preserve unavailable metrics as unavailable; do not map missing sources to zero.
8. Add rate limits and audit events at the HTTP boundary before public exposure. Do not log session tokens or sensitive employee information.

## Minimal route acceptance tests

- Anonymous request: rejected; no domain/database access.
- Authenticated staff read of manager-only metrics or roster: forbidden.
- Manager A reads venue A; Manager B cannot read or mutate venue A by changing any client-controlled venue field.
- Revoked/expired session: rejected.
- Cookie-authenticated write without valid CSRF token or with foreign Origin: rejected.
- Valid manager write with stale roster revision: conflict; no mutation.
- Valid manager write with current revision: only venue-scoped synthetic data changes and an audit record is attributable to the authenticated principal.
- Operational statistics preserve the domain's unavailable/zero/stale distinctions and timezone-aware provenance.

## Explicit non-goals

No public endpoint, deployment, external identity provider, payment activation, real staff/customer data, mobile attendance punches, supplier/customer communications, or additional spend. Do not add a new framework or runtime until the existing application structure and dependencies have been recovered and reviewed.

## Evidence still required

The complete repository tree, current `develop` head SHA, actual HTTP application/framework (if any), session implementation, CSRF/origin middleware, authorization dependencies, database connection lifecycle, migration/test commands, CI configuration and secret scan results remain to be verified. A domain unit test is not a substitute for these checks.

## Next implementation dependency

Recover the complete current `develop` checkout and test environment. Then implement the smallest authenticated, server-derived-venue manager read route using the existing framework if present; otherwise first propose a narrowly scoped Python-only framework choice with dependency and deployment implications. Keep the route inaccessible externally until all acceptance tests pass.
