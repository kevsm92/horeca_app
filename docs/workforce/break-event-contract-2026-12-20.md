# Workforce break-event contract (2026-12-20)

Status: design increment only; no runtime implementation or legal approval is implied.
Scope: append-only break start/end events for fictional workers, associated with a venue-scoped shift. This is a prerequisite for later timesheet and employee self-service work.

## Invariants

- The server resolves the authenticated worker and venue from the trusted session/membership context. Request payloads cannot choose a worker or venue.
- A break event references a shift belonging to that worker and venue. The shift must be in a state that permits time recording.
- At most one open break may exist per worker/shift. Starting a second break is a conflict, not an overwrite.
- Ending a break must reference the currently open break. Duplicate end requests are idempotent only when they repeat the same event identity; a distinct competing end is a conflict.
- Store UTC instant plus the venue's IANA timezone identifier and the observed local offset. Never derive elapsed duration from wall-clock subtraction across DST boundaries.
- Events are append-only. Corrections are separate manager-reviewed adjustment records with reason, actor, timestamp and a link to the original event; never edit or backdate source events.
- A missing end remains visibly open/exceptional for human review. Do not silently auto-close, infer a break, or deduct wages.
- Break data is visible only to the employee concerned and authorized venue managers/HR roles under least privilege. No diagnosis or unrelated health data belongs here.

## Proposed event shape

`BreakEvent`: `event_id` (opaque stable ID), `venue_id` (server-derived), `worker_id` (server-derived), `shift_id`, `kind` (`started` | `ended`), `occurred_at_utc`, `venue_timezone`, `utc_offset_minutes`, `recorded_at_utc`, `idempotency_key`, `source` (approved kiosk or manager correction workflow), `supersedes_event_id` (nullable, correction provenance only).

Do not accept client-supplied `recorded_at_utc`, venue, worker, or authorization claims. The kiosk identity and its permissions must be independently authenticated before enabling writes.

## Transaction boundary

Within one database transaction: authenticate and resolve scope; verify shift ownership and state; enforce unique-open-break constraint; insert immutable event; update any disposable current-state projection; append audit provenance. Roll back all changes on failure. A unique partial index or equivalent transactional constraint should enforce one open break per worker/shift, rather than relying on a prior read alone.

## Minimum tests before implementation is enabled

1. Worker A cannot read or mutate worker B's events, including same-venue peers.
2. Venue A cannot address Venue B shift/event IDs.
3. Two concurrent starts produce exactly one open break.
4. Two concurrent distinct ends cannot produce contradictory closure.
5. Exact retry with the same idempotency key returns the original result without a second event.
6. DST spring-forward and fall-back elapsed durations use UTC instants correctly.
7. Missing end is surfaced as an exception; no automatic wage deduction or silent closure occurs.
8. Correction requires manager authorization, reason and immutable linkage; original events remain unchanged.
9. Kiosk-only write policy rejects untrusted/mobile worker self-punch requests until a separately approved policy exists.

## Dependencies and non-goals

Requires verified authenticated Python HTTP boundary, server-derived tenant context, worker/shift domain ownership, role authorization, database transaction support and audit storage. The currently inspected repository README describes operational KPI work as framework-neutral and explicitly says no public HTTP endpoint exists; therefore this document does not claim an API is available.

No payroll export, pay calculation, penalties, automated attendance inference, mobile punch capability, external notification, production data, deployment or paid dependency is introduced. Validate Belgian working-time and applicable sector rules with qualified review before turning policy assumptions into enforceable rules.
