# Session and CSRF hardening contract

**Status:** design contract; not an implementation or deployment approval  
**Scope:** Python HTTP application only. No Node/Express runtime, external identity provider, paid service, or live integration is introduced.

## Current verified boundary

The repository's `develop` README describes the operational KPI slice as framework-neutral and explicitly says it does not expose a public HTTP endpoint. Authentication, RBAC, venue resolution, and live source adapters remain release-gated. Therefore this document specifies the minimum session boundary for a future Python HTTP adapter; it does not claim that login, cookies, CSRF defenses, or revocation currently exist.

## Session lifecycle

- Authenticate only through a server-controlled credential verifier. Never accept a venue identifier, role, employee identity, or permission from an untrusted browser field as authoritative.
- Generate an opaque, cryptographically random session identifier. Store only a one-way digest of the identifier server-side; bind the record to the authenticated principal, server-resolved venue context, issued-at time, idle expiry, absolute expiry, and revocation state.
- Rotate the identifier after authentication and every privilege/context elevation. Invalidate the prior identifier atomically to prevent session fixation.
- Logout revokes the server-side session; deleting the browser cookie alone is insufficient. Support administrator/manager revocation and credential-change revocation.
- Reject expired, revoked, unknown, malformed, or venue-inconsistent sessions. Fail closed when the session store is unavailable.
- Do not persist session identifiers or credentials in logs, analytics, URLs, local storage, or error messages.

## Cookie policy

For browser sessions use a host-only cookie with `Secure`, `HttpOnly`, and `SameSite=Lax` (or stricter where compatible), an explicit `Path=/`, and no `Domain` attribute. Production must use HTTPS. Development may use a separately named non-secure cookie only on loopback; never silently downgrade a production configuration. Set bounded `Max-Age` consistent with server-side idle and absolute expiry. Clear with matching cookie attributes on logout.

## CSRF and browser-origin defenses

- Require a synchronizer CSRF token for every state-changing cookie-authenticated request, including JSON endpoints; compare in constant time. Bind token validity to the session and rotate it with session rotation.
- Require an exact allowlisted `Origin` for unsafe browser requests. If `Origin` is absent, apply a deliberate strict `Referer` origin fallback; reject absent or malformed origin evidence rather than wildcarding.
- Treat `SameSite` as defense in depth, not the sole CSRF control. Reject cross-origin credentialed CORS; do not reflect arbitrary origins or allow credentials with wildcard origins.
- Keep GET/HEAD/OPTIONS side-effect free. State changes use non-safe methods and require CSRF validation.
- Do not accept CSRF tokens from query strings. Define a consistent header or form field contract.

## Abuse controls and operational safety

- Rate-limit login and recovery attempts by multiple privacy-conscious dimensions; return generic authentication errors and avoid account enumeration.
- Bound request body sizes and session-store lookups. Use secure, constant-time comparisons for secrets/tokens.
- Use server-derived venue membership and role authorization on every protected request. A valid session is not itself permission to access roster, HR, or operational records.
- Never expose mobile clock-in/out: attendance remains kiosk-only under the approved product boundary.
- Keep synthetic staff and venue data only until security and privacy approval. Do not collect health diagnoses; absence workflows may hold only necessary dates/status behind separately authorized HR access.
- Do not deploy a public backend until authentication, CSRF, venue isolation, authorization, secret hygiene, rate limiting, and relevant negative tests are implemented and independently verified.

## Required focused tests before enabling the adapter

1. Cookie flags, host-only scope, HTTPS enforcement, bounded expiry, rotation, and logout cookie clearing.
2. Server-side logout revocation; revoked/expired/unknown session rejection; store outage fails closed.
3. Session fixation: pre-authentication identifier is unusable after login; privilege elevation rotates the identifier.
4. CSRF missing, incorrect, expired, and cross-session tokens are rejected for every unsafe method; valid token succeeds.
5. Origin allowlist exact-match tests; hostile, null, malformed, missing, and credentialed wildcard CORS origins are rejected.
6. Safe methods cannot mutate state; unsafe methods cannot bypass CSRF through content-type or alternate route variants.
7. Login throttling and generic error responses; secrets and session identifiers are absent from logs.
8. Cross-venue and insufficient-role requests fail even with a valid session; venue is derived from trusted membership, never request input.

## Implementation sequence

1. Identify and pin the actual Python HTTP framework and trusted session-store abstraction in the repository.
2. Implement the session record and lifecycle with transactional rotation/revocation.
3. Add cookie configuration and CSRF/origin middleware.
4. Add authentication, authorization, venue-isolation, abuse-control, and negative tests.
5. Only then connect manager roster/KPI reads. Keep public deployment disabled until the full release gate passes.

**Cost and data constraints:** €0 additional spend; no new accounts, credentials, subscriptions, external calls, real staff/customer data, or production deployment.