# QR ordering session boundary — implementation gate

**Status:** architecture-only prerequisite; no HTTP route or customer-facing flow is implemented by this document.

## Scope

Define the server-side identity boundary for a diner QR session before adding any QR cart or order-submission endpoint. A QR code identifies a venue/table context; it is not an authentication credential and must never authorize access to an existing order, staff functions, or another venue.

## Contract

- Resolve the QR token server-side to an active venue and physical table. Treat the token as an opaque, high-entropy identifier; store only a verifier/hash where practical. Do not accept a client-supplied `venue_id`, `table_id`, or seating-session ID as authority.
- Create a short-lived diner session bound server-side to exactly one venue, table, and (where relevant) active seating session. Generate an unpredictable session secret; store only a hash server-side. Return it only in a Secure, HttpOnly, SameSite cookie over HTTPS once deployment is independently approved.
- Every cart read/write and order-submit operation must resolve the session from the cookie and re-check that the referenced venue, table, and seating session remain active. Reject expired, revoked, mismatched, or closed-session requests. Never fall back to a venue or table supplied in JSON.
- Enforce CSRF protection for cookie-authenticated state changes: strict allowed Origin validation, a session-bound anti-CSRF token, and rejection of missing/invalid tokens. SameSite is defense in depth, not the sole CSRF control.
- Rate-limit QR token resolution and session creation; make creation idempotent only within a bounded request window. Do not allow repeated requests to create unbounded sessions.
- Keep diner permissions separate from staff/manager roles. Diner sessions cannot read staff records, roster, operational KPIs, payment credentials, or other tables' carts/orders.
- A session is not proof of payment. Checkout may create a pending, unpaid order only after explicit guest confirmation and server-side price/menu revalidation. No payment provider, capture, refund, or real transaction is in scope.
- Record minimal security audit events (session created/revoked/expired and denied cross-scope access) without retaining unnecessary device fingerprints or guest identity.

## Required negative tests before route exposure

1. A token for venue A cannot resolve venue B or a different table.
2. Altering JSON venue/table/session identifiers has no effect on server-derived scope.
3. Expired, revoked, closed-table, and closed-seating-session cookies are rejected.
4. Missing/incorrect Origin and missing/incorrect CSRF token reject all state-changing requests.
5. A diner cookie cannot access staff/manager endpoints or another diner's cart/order.
6. Replaying a session-creation request does not create unlimited sessions.
7. Menu price/availability changes between cart display and submission are revalidated; stale prices cannot be charged.
8. No endpoint reports payment as captured or paid without a separately verified payment event (currently unavailable by policy).

## Release gate

The current repository evidence includes framework-neutral Python operational-statistics code and tests, but no verified Python HTTP application, session middleware, CSRF middleware, or diner-session persistence layer. Therefore this contract is not an implementation and does not authorize public exposure. The next code increment must first inspect and select the existing Python persistence/framework architecture, then implement the session store and focused unit tests before adding any route. Deployment remains blocked until authentication, CSRF, venue isolation, authorization, secret hygiene, and relevant integration tests are verified.

All examples and future fixtures must use synthetic venue/table identifiers. No external communications, payment activation, production data, or additional spending.
