# 2026-12-18 — Venue kiosk enrollment and revocation boundary

**Milestone:** define the trusted device lifecycle required before any attendance punch can be accepted.  
**Status:** architecture contract only; no device credential, endpoint, or live kiosk is enabled.

## Verified dependency

The current workforce attendance projection is a pure venue-scoped state projector in `horeca_ops/attendance.py`. The attendance event contract requires the venue to be derived from a registered kiosk, not from request data. This document specifies that missing trust boundary; it does not duplicate punch transitions, break handling, or employee attendance projections.

## Device record

A registered kiosk record contains:

- server-generated immutable `device_id`;
- server-owned `venue_id`;
- human-readable administrator label and fixed device purpose (`attendance_kiosk`);
- credential verifier (a strong one-way hash of a randomly generated high-entropy secret; never the raw secret);
- creation, last-rotation and revocation timestamps in UTC;
- creator/revoker actor IDs and audit event references;
- state `PENDING_ACTIVATION`, `ACTIVE`, or `REVOKED`;
- optional operational metadata such as app version, without worker tracking or camera/microphone permissions.

Do not store a reusable plaintext device secret, expose credential hashes, or use a device-supplied venue identifier as authority.

## Enrollment and activation

1. A venue administrator with an explicit `venue.devices.enroll` capability requests enrollment for their resolved venue.
2. The server creates a pending device record and a single-use activation challenge with a short expiry.
3. An authorized setup flow proves possession of the challenge and receives a one-time device secret. The secret is displayed only once and is not included in logs, audit events, analytics, or support exports.
4. The kiosk stores the secret in its operating-system protected secret store where available; if secure storage is unavailable, activation is blocked rather than falling back to plaintext configuration.
5. The server stores only a password-hash/KDF verifier appropriate for high-entropy secrets and marks the device active after successful proof.
6. Enrollment and activation each append an audit event containing actor, venue, device, server timestamp and outcome, but no secret or challenge value.

No email, SMS, push message, or third-party identity service is required by this contract.

## Request authentication and venue resolution

For each kiosk request:

- authenticate the device secret using constant-time verifier comparison;
- load the device record by its server-known identifier;
- require `ACTIVE` state and an unexpired credential;
- derive venue exclusively from that record;
- resolve the worker within that venue and require active membership;
- authorize only the kiosk attendance-write capability;
- reject client-supplied `venue_id`, `source`, actor identity, or privilege fields.

Responses must not reveal whether a device or worker identifier belongs to another venue. Rate limits and generic authentication failures must avoid credential enumeration. Never return the verifier or secret in a response.

## Rotation, revocation and incident handling

- Rotation requires an authenticated venue administrator with `venue.devices.rotate`, recent re-authentication, and explicit device selection.
- Rotation creates a new verifier and invalidates the previous credential atomically. A failed rotation leaves the prior credential active; a successful rotation cannot leave both credentials valid.
- Revocation requires `venue.devices.revoke` and an explicit reason category. It is immediate and irreversible for that device identity; re-enrollment creates a new device ID.
- Revoked, pending, expired, unknown and malformed credentials all fail closed.
- Revocation racing a punch must serialize on device state: a punch accepted before revocation remains in the immutable ledger; a request after revocation is rejected. No accepted event is deleted.
- A lost or suspected-compromised kiosk is revoked first. Any subsequent review of punches is a separate, attributable manager process; do not silently rewrite attendance.

## Minimum acceptance tests before implementation

1. A manager without the enrollment capability cannot enroll a device.
2. A venue A administrator cannot enroll or inspect a venue B device.
3. Activation challenge is single-use, expires, and cannot be replayed.
4. Raw secret is returned once only; database, logs, audit and error responses contain no raw secret.
5. Wrong, revoked, pending and rotated-away credentials are denied.
6. A valid active device derives venue from its stored registration even if the request body supplies another venue.
7. Worker lookup is restricted to the registered venue and foreign-worker existence is not disclosed.
8. Rotation invalidates the old credential atomically; injected failure preserves the previous active credential.
9. Revocation racing a punch has one serialized outcome and never deletes an already accepted event.
10. Kiosk credentials cannot read rosters, edit shifts, approve corrections, export HR records, or access other devices.
11. Authentication failures are rate-limited without exposing credential/device existence.
12. Audit records identify the responsible administrator and server time but never contain credential material.

## Privacy and operational limits

A kiosk is a shared venue terminal, not a worker-owned mobile app. It must not enable GPS, facial recognition, biometric matching, continuous location, audio/video capture, or individual productivity tracking. A device outage must be surfaced as unavailable; staff must follow a separately approved manual fallback procedure, and later reconciliation must preserve actual observation time, server receipt time and reviewer provenance rather than fabricate backdated events.

## Implementation gate

Implement only after the repository's authentication/session, capability authorization, SQLite transaction conventions, audit store and deterministic test collection are verified. The current attendance projector is not a persistence layer or HTTP endpoint. Do not expose a public kiosk endpoint until authentication, CSRF/origin controls where applicable, venue isolation, authorization, secret hygiene, concurrency tests and retention policy are verified.

No real staff data, live device, public endpoint, external communication, paid service or deployment is enabled. Synthetic-only; €0 additional spend.
