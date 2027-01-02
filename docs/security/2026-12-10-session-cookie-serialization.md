# Session cookie serialization increment — 2026-12-10

## Scope

Adds a framework-neutral serializer for the production browser session cookie and a matching clearing header. This is a narrow prerequisite to the future Python HTTP adapter; it does not add authentication, session persistence, route middleware, or a deployable service.

## Contract

- Cookie name: `__Host-horeca_session`.
- Fixed attributes: `Path=/; Secure; HttpOnly; SameSite=Lax`.
- No `Domain` attribute, as required for the `__Host-` prefix.
- Positive integer `Max-Age` only; booleans, floats, strings, zero and negative values are rejected.
- Session token is restricted to URL-safe base64 characters. CR/LF, separators, equals signs and attribute injection are rejected.
- Clearing emits the same name, path and security attributes with `Max-Age=0`.

## Verification

Focused local pytest run: 11 passed. Coverage includes valid serialization, exact fixed flags, absence of Domain, token injection rejection, invalid lifetime rejection, and matching clear-cookie scope. Existing token entropy/digest, constant-time CSRF comparison and exact HTTPS Origin tests also pass.

## Limits and next dependency

The serializer must be wired into a real HTTP response only after the Python application framework, server-side session store, rotation/revocation lifecycle, CSRF middleware, authorization and venue resolution are implemented and tested. A string-level test does not prove browser acceptance, HTTPS termination, proxy configuration, or runtime cookie behaviour. Keep the application offline; no public endpoint or deployment is authorized by this increment.
