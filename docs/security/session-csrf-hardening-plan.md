# Session and CSRF hardening gate

Status: design-only. Implementation is blocked until the authenticated Python HTTP application and session middleware are located and inspected. This document does not assert that any control is implemented.

## Session requirements
- Generate session IDs with a cryptographically secure random generator; store only a one-way digest server-side.
- Rotate IDs after authentication and privilege/venue-context elevation; invalidate the previous ID.
- Enforce server-side idle and absolute expiry. Logout and administrative revocation invalidate state immediately.
- Cookies: HttpOnly, Secure in HTTPS deployments, SameSite=Lax or stricter where compatible, Path=/, and no broad Domain. Keep local HTTP development configuration separate; never weaken production settings.
- Never put session IDs in URLs, JavaScript-accessible storage, logs, analytics, or errors.

## CSRF and browser-origin policy
- Require a session-bound synchronizer CSRF token for every state-changing cookie-authenticated request, including JSON requests.
- Compare tokens in constant time; reject missing, malformed, stale, or mismatched tokens before mutation.
- Validate Origin against an explicit configured allowlist for unsafe methods. Referer is a documented fallback only when Origin is absent. Reject absent/opaque origins unless a separately authenticated non-browser client flow is explicitly designed.
- SameSite is defense in depth, not the CSRF control itself. Never enable wildcard credentialed CORS.
- GET/HEAD/OPTIONS must be side-effect free. State changes use POST/PUT/PATCH/DELETE with CSRF validation.

## Authorization and tenant boundary
- Resolve venue identity from the authenticated server-side principal/session, never caller-controlled venue headers, query parameters, or body fields.
- Authorize action and resource on every request. A valid session alone grants no manager capability.
- Deny by default when role or venue membership is missing or ambiguous.
- Keep privileged HR data separate; general manager endpoints must not expose staff health or payroll details.

## Throttling and failure behavior
- Apply bounded rate limits to login, session creation, CSRF failures, and recovery endpoints using privacy-minimized signals.
- Return generic authentication failures; do not reveal account existence.
- Fail closed if session storage, venue resolution, CSRF validation, or authorization dependencies are unavailable.

## Focused acceptance tests required
1. Unauthenticated requests to protected routes are rejected.
2. Missing, invalid, cross-session, and expired CSRF tokens reject unsafe requests without persisted mutation.
3. Wrong/missing Origin rejects browser unsafe requests; an allowed Origin succeeds only with a valid CSRF token.
4. GET requests cannot mutate state.
5. Session ID changes on login and privilege elevation; old IDs stop working.
6. Logout, expiry, and server-side revocation immediately invalidate the session.
7. Venue-A cannot read or mutate venue-B resources even when B identifiers are supplied in path/body/header.
8. Staff cannot call manager-only roster or operational-statistics actions.
9. Rate limits activate without leaking account existence; storage failure denies access.
10. Cookie attributes and production HTTPS configuration are asserted in integration tests.

For every negative test, assert both denial and no database mutation. Run against the actual Python HTTP stack and persistent test database; pure helper tests are insufficient.

## Integration sequence
1. Locate and verify the current Python HTTP entry point, middleware order, session store, login/logout routes, and tests on develop.
2. Add lifecycle and cookie policy to that existing stack; do not introduce a second authentication framework.
3. Add CSRF and Origin middleware for cookie-authenticated unsafe methods.
4. Bind venue and role authorization to the authenticated principal and test route-by-route.
5. Run focused regression tests and secret/synthetic-data checks; inspect CI status.
6. Only after all gates pass may a separate deployment review consider exposure.

## Explicit non-claims and blockers
No live session implementation, CSRF middleware, route inventory, or passing integration test was verified in this run. The accessible README describes the operational KPI slice as framework-neutral and explicitly says it has no public HTTP endpoint; the accessible paths did not reveal a Python application entry point. Reconcile this design with the actual code before implementation. No deployment, external account, provider activation, or spending is authorized by this design.