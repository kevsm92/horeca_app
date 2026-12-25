# Kiosk device enrollment and credential lifecycle — 2026-12-25

## Delivered increment

A local SQLite domain component covers venue-manager-authorized kiosk enrollment, authentication, credential rotation and revocation. Device IDs are generated server-side; the venue association is resolved from the device registry, not accepted from a kiosk request. Only SHA-256 credential digests are persisted. The plaintext high-entropy secret is returned once at enrollment or rotation. Lifecycle changes append immutable audit events.

## Boundary and safety

- This is not an HTTP route, device provisioning protocol, or production authentication claim.
- The calling application must supply a trusted manager identity and a server-derived venue authorization callback.
- Device secrets must be delivered to an enrolled device through a separately approved secure provisioning process; this component deliberately does not transmit them.
- No raw credentials, real venues, staff, or device telemetry are included in fixtures.
- Authentication returns a venue-bound principal shape; callers must adapt it to the attendance-store trust boundary and enforce request throttling, secure transport, CSRF/origin policy where browser-mediated, secret rotation procedures and revocation propagation.
- Revocation prevents future authentication. Existing authenticated sessions would need a separate short-lived/revocation-aware session design before exposure.

## Focused tests

`backend/test_kiosk_device_registry.py` covers digest-only persistence, invalid credentials, manager authorization, rotation invalidation, revocation, cross-venue denial, immutable audit and timezone-aware timestamps. Local execution is reported separately from CI.

## Next dependencies

1. Integrate the returned device principal with the kiosk attendance event store without accepting venue or device identity from request bodies.
2. Add authenticated request throttling and device session expiry/revocation checks before any network route.
3. Add a secure one-time provisioning workflow and operational lost-device response; never display stored secrets.
4. Verify the complete backend test suite and package/import layout before any public listener.
