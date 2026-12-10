# Workforce foundation: break-event contract

**Milestone:** 2026-12-11 — bounded domain contract for staff break tracking  
**Status:** design only; no runtime implementation or automated tests were possible in this run.

## Scope

Define append-only break events for a venue-scoped staff member and an assigned shift. This contract covers break start/end and manager-reviewed correction provenance. It does not implement payroll, wage deductions, attendance penalties, mobile punching, or employee surveillance.

## Event model

A break event is an immutable record with:

- `event_id`: server-generated stable identifier.
- `venue_id`, `staff_id`, `shift_id`: server-authorized references; never accepted as authority merely because a client supplied them.
- `event_type`: `break_started` or `break_ended`.
- `occurred_at_utc`: server timestamp in UTC.
- `venue_timezone`: IANA timezone captured from the venue configuration at event creation.
- `local_offset_minutes`: resolved offset at the event instant, retained for audit across DST changes.
- `recorded_by`: authenticated actor identifier and actor role.
- `source`: approved fixed kiosk only; no mobile punch path.
- `idempotency_key`: unique within the authenticated actor and venue scope.
- `supersedes_event_id`: optional reference used only by an explicit correction workflow.
- `reason_code` and `manager_approval`: required for corrections, with approver identity and timestamp.

A derived break interval pairs one valid start with one later end for the same staff member and shift. The event log remains authoritative; derived intervals are rebuildable.

## Invariants

1. Resolve venue membership, staff assignment, shift ownership, and actor permission on the server for every write and read.
2. Enforce a unique idempotency key in its scope; retries return the original result and do not create duplicate events.
3. Reject an end without an unmatched start, a second active start, or an end preceding its start.
4. Do not silently overwrite, delete, backdate, or convert an event. Corrections append a superseding event and preserve the original.
5. A manager correction requires a reason and a distinct authorized approver; self-approval is forbidden.
6. DST ambiguity is resolved by storing UTC instant plus the venue IANA timezone and offset. Never reconstruct the instant from a local wall-clock string alone.
7. Break duration is a factual recorded interval, not a legal conclusion about compliance. Missing or unusual records are flagged for human review, never automatic penalties or wage deductions.
8. Staff can inspect their own records and submit a correction request; privileged HR fields remain outside this event stream.

## Minimal API contract (not yet implemented)

- `POST /api/v1/workforce/shifts/{shift_id}/break-events` — authenticated kiosk event; server derives venue and staff identity from trusted session/device assignment.
- `GET /api/v1/workforce/me/break-events?from=...&to=...` — employee's own records only.
- `POST /api/v1/workforce/break-corrections` — employee request or manager proposal; approval is a separate authorized action.

Responses must distinguish validation conflict, forbidden access, missing shift, and idempotent replay. Do not expose a caller-selectable venue parameter as an authorization boundary.

## Required focused tests before implementation can be considered safe

- Duplicate idempotency key replay creates one event.
- Cross-venue shift/staff identifiers are rejected even when guessed.
- Staff can read own events but cannot read another worker's events.
- Manager-only correction approval; approver cannot approve their own correction.
- Invalid transition (end without start, duplicate start, end before start) is rejected.
- DST spring-forward and fall-back cases preserve the UTC instant and captured venue offset.
- Original event remains present and unchanged after correction.
- Kiosk source restriction rejects mobile-originated writes.

## Explicit non-goals and release gates

No public endpoint, real staff records, payroll export, automatic legal compliance determination, employee scoring, sanctions, or wage adjustment. Implementation depends on verified authentication/session controls, venue resolution, role grants, kiosk device authorization, retention policy, and a tested append-only persistence layer. Until those exist, keep this contract offline and use synthetic fixtures only.
