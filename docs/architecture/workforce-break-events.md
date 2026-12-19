# Workforce break-event contract (2026-12-19)

Status: architecture increment; not an implemented attendance endpoint.

## Scope

Define the smallest auditable break-tracking unit for the fictional workforce foundation. This contract covers break start/end events only. It does not infer presence from a roster, create mobile punches, calculate wages, or apply employment penalties.

## Domain model

A break record belongs to exactly one venue, one staff identity and one attendance session. Store:

- immutable record ID;
- server-resolved venue ID and staff ID;
- attendance-session ID;
- event kind: `break_started` or `break_ended`;
- UTC instant plus the venue's IANA timezone identifier captured for display/audit;
- actor identity and actor role (staff kiosk or authorized manager);
- source/idempotency key;
- optional correction reference, reason and approving manager.

Do not store diagnosis, free-form health details, continuous location, or camera-derived observations in this model.

## State and invariants

1. A break can start only for an existing, currently open attendance session in the same venue.
2. At most one break may be open for an attendance session.
3. An end event must reference the currently open break; an end without a start is rejected.
4. Events are append-only. A correction is a new, linked event with reason and authorized reviewer; it never rewrites the original timestamp.
5. The event's venue and staff scope are derived from the authenticated principal and trusted session, never accepted as authority from request JSON.
6. Repeated idempotency keys return the original result; reuse with a different payload is a conflict.
7. Concurrent starts must serialize at the persistence boundary (transaction plus uniqueness/locking strategy), so only one succeeds.
8. Store instants in UTC; retain the IANA venue timezone for rendering. DST ambiguity must not be resolved by accepting a client-local wall-clock timestamp as authoritative.
9. A schedule is not evidence that a person clocked in or took a break. Missing data remains unknown, not zero-duration or compliant.
10. No automated discipline, wage deduction, or penalty is derived from these records.

## Minimal API shape (future authenticated Python service)

- `POST /api/v1/attendance-sessions/{session_id}/breaks` — start; idempotency key required.
- `POST /api/v1/attendance-sessions/{session_id}/breaks/{break_id}/end` — end; idempotency key required.
- `GET /api/v1/me/attendance-sessions/{session_id}/breaks` — employee's own records.
- Manager reads/corrections require an explicit venue-scoped permission; employee reads are self-only.

All routes require an authenticated session, server-side venue resolution, CSRF protection for cookie-authenticated writes, authorization before data access, and generic cross-venue not-found/forbidden handling that does not disclose record existence. These controls are release gates, not assumed present.

## Focused acceptance tests required before implementation is exposed

- start then end produces one complete interval with both immutable events;
- duplicate start request is idempotent; same key/different body conflicts;
- second concurrent start loses without creating a second open break;
- end-without-start and double-end are rejected;
- closed/nonexistent attendance session cannot accept a break;
- cross-venue session and break IDs cannot be read or mutated;
- staff cannot read another staff member's records;
- unauthorized manager cannot correct; authorized correction preserves original event and records reason/approver;
- UTC instant and venue timezone survive DST boundary serialization;
- scheduled-only staff are never represented as clocked-in or on-break.

## Current implementation boundary

The repository README describes the operational KPI slice as framework-neutral and explicitly says authentication, RBAC, venue resolution and live source adapters remain follow-up work. The currently reachable source in this run did not expose the workforce implementation files or a runnable test suite through the available repository file reads. Therefore this document is a versioned design increment only: no endpoint, database migration, automated test, or runtime behavior is claimed as implemented. Keep the service offline until the security gates and tests above are verified.

## Next dependency

Recover/inspect the actual Python source tree and existing attendance-session model, then implement the transactionally enforced break state machine in that framework. Do not introduce a second persistence layer or expose these routes before authenticated venue-scoped authorization and CSRF are verified.
