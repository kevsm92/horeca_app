# Kiosk attendance event persistence — 2026-12-24

Implemented an offline SQLite event store for the previously documented kiosk attendance contract.

- Server-resolved kiosk venue/device identity; no request-supplied venue authority.
- Active same-venue staff membership is checked through a trusted callback.
- Append-only clock-in/out and break-start/end events, UTC server timestamps, optional diagnostic device timestamp, schema version and immutable source marker.
- Per-venue/device idempotency key with canonical-payload replay and conflict on changed payload.
- SQLite immediate transaction protects event insertion and attendance-state projection together.
- State machine rejects orphan clock-out/break-end, duplicate clock-in, duplicate break-start and clock-out during an open break.

Tests are added in backend/test_kiosk_attendance_events.py. This remains a domain/store slice, not a public endpoint or complete kiosk authentication system. Device enrollment, employee identity integration, rate limiting, CSRF/origin protection and session/access revocation remain prerequisites. Synthetic fixtures only.
