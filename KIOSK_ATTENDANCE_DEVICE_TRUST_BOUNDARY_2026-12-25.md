# Kiosk authentication-to-attendance trust boundary — 2026-12-25

## Scope of this increment

Define the next safe integration seam between the existing kiosk device registry and the append-only attendance event store. This is a contract/design increment only: no HTTP route, session, network listener, provisioning channel, or production authentication claim is added.

## Verified source state at this revision

- `backend/kiosk_device_registry.py` issues a random device ID and high-entropy credential, stores only a SHA-256 digest, derives venue association from the registry, supports credential rotation/revocation, and appends immutable lifecycle audit events.
- `backend/kiosk_attendance_events.py` is the SQLite attendance event store. Its documented caller boundary requires a server-resolved device and venue principal, trusted active same-venue staff membership lookup, server UTC timestamps, and idempotent append semantics.
- `backend/test_kiosk_device_registry.py` covers enrollment, digest-only persistence, failed authentication, manager authorization, rotation, revocation, cross-venue denial and append-only audit.
- The previous attendance persistence slice is documented in `KIOSK_ATTENDANCE_PERSISTENCE_2026-12-24.md`.

## Required integration contract

1. Authenticate a device by calling `authenticate_kiosk(db, device_id, credential)` against the authoritative device registry.
2. Construct the attendance caller context exclusively from the returned `AuthenticatedKiosk` value. Never accept `venue_id`, `device_id`, employee ID, role, or manager identity as authoritative request-body claims.
3. Before each attendance write, re-read the device registry and verify that the device remains enabled and its credential generation is still current. Do not rely on a long-lived cached principal: a credential rotation or revocation must invalidate the old generation on the next write.
4. Bind the attendance store's `device_id` and `venue_id` arguments to that verified principal. Resolve staff membership with a trusted server-side callback scoped to the principal's venue; a caller-supplied venue or membership flag is forbidden.
5. Keep idempotency keys scoped to the authenticated venue/device pair. A replay with an identical canonical payload may return the original result; a changed payload under the same key must conflict.
6. Keep device authentication failures generic. Before any HTTP exposure, add per-device and per-source throttling, bounded credential/session lifetime, secure transport, request-size limits, security logging without secrets, and revocation-aware session checks. Browser-mediated routes additionally require explicit origin/CSRF controls.
7. Do not log, export, or persist the plaintext credential. Deliver enrollment/rotation secrets only through a separately approved secure, one-time provisioning procedure; this increment intentionally does not invent one.

## Required focused integration tests before route work

- Valid enrolled device can append an attendance event; the event's venue/device fields equal the registry principal even if the request payload contains conflicting venue/device values.
- Disabled device and stale credential generation are rejected on every subsequent write, including after a principal was previously authenticated.
- Cross-venue staff membership is denied; no attendance event or projection mutation is written.
- Same idempotency key and same canonical payload is replay-safe; changed payload conflicts.
- Credential rotation invalidates prior sessions/principals; revocation blocks both authentication and writes from previously authenticated contexts.
- Authentication or membership lookup failure leaves the attendance event ledger and projection unchanged.

## Explicit non-goals and blockers

No mobile punch flow, employee surveillance, real staff data, device telemetry, camera capture, public API, live notification, paid service, or external credential delivery. The current modules are offline domain components; no verified HTTP session/authentication stack is available at this boundary. Do not expose a public endpoint until route authentication, authorization, tenant isolation, CSRF/origin policy, throttling, secret hygiene and focused integration tests are implemented and verified.

## Next implementation dependency

Implement a single transaction-aware attendance command wrapper that authenticates/revalidates the device inside the write boundary, then calls the existing event store with server-derived identity. Its tests must prove revocation/rotation races cannot write after invalidation. Only after that should a route adapter be considered.
