# HORECA Time — interrupted break provenance v1

Status: implementation-ready domain specification; not an enabled API or legal compliance determination.
Date: 2026-12-29
Target: `develop` via review
Data: synthetic only; no employee records or punch events are created.

## Scope

Define how the kiosk-only HORECA Time domain records a break that is interrupted by work, without silently treating the interrupted period as a completed uninterrupted break. This is separate from the already documented shift-swap/availability workflow and does not add mobile punch capability.

## Record model

A break is an append-only sequence of events, not an editable duration field:

- `BREAK_STARTED`: server timestamp, venue, employment-episode reference, attendance-session reference, kiosk/device reference, idempotency key and event ID.
- `BREAK_INTERRUPTED`: server timestamp and a minimal reason category (for example `SERVICE_RECALL`, `SAFETY_EVENT`, `OTHER`). No free-text health or personal details.
- `BREAK_RESUMED`: server timestamp, linked to the same break episode.
- `BREAK_ENDED`: server timestamp, closing the break episode.
- `BREAK_CORRECTION_REQUESTED`: employee-submitted proposed correction, reason category, referenced event IDs and submission timestamp. It is a request, never a rewrite.
- `BREAK_CORRECTION_REVIEWED`: authorized manager decision, reviewer, timestamp, decision and reason code. Approval appends an adjustment referencing original events; it does not alter or delete them.

Each event stores its source timezone context only as display metadata; the authoritative instant is server-generated UTC. Preserve the venue's IANA timezone for rendering. Kiosk identity and server clock health are recorded so device-local clock values are never authoritative.

## State and duration semantics

States: `NOT_ON_BREAK` -> `ON_BREAK` -> `INTERRUPTED` -> `ON_BREAK` -> `BREAK_ENDED`.

- A second start while a break episode is open is rejected.
- An interruption is not an end; it must not count as uninterrupted break time.
- Resume is permitted only from `INTERRUPTED`; end is permitted from `ON_BREAK` or `INTERRUPTED` and closes the episode with the interruption visible.
- Total elapsed span, uninterrupted segments, interruption duration and any approved adjustment are reported separately. Never silently add interrupted work time to rest time.
- Do not infer whether a break is legally sufficient from elapsed time alone. Sectoral collective agreements, work regulations, worker category and approved derogations can alter the applicable rules. Store the applicable rule-set/version only after a venue's qualified review; otherwise report `RULE_REVIEW_REQUIRED`, not pass/fail.
- A missing end, duplicate event, clock anomaly or out-of-order event remains an explicit exception requiring review. Do not fabricate a timestamp or backdate an event.

## Transaction and authorization invariants

1. Kiosk punches remain shared-kiosk-only; no employee mobile punch route or browser-side timestamp is introduced.
2. Resolve venue, employee episode and attendance session from the authenticated kiosk/staff context, never from untrusted client venue IDs.
3. Enforce one open break episode per attendance session with a database uniqueness/transactional invariant.
4. Require a unique idempotency key per event; replay returns the original outcome and creates no second event/audit record.
5. Reject events for inactive/offboarded identities, revoked kiosks, a different venue, closed attendance sessions or invalid state transitions.
6. Persist the event and audit/outbox record atomically. If audit persistence fails, roll back the event.
7. Only the employee concerned may submit a correction request for their own break; only a venue-authorized reviewer may decide it. A requester cannot review their own request.
8. Correction approval appends an adjustment with before/after interpretation and reviewer provenance. It never mutates the raw event stream.
9. Keep break records out of ordinary manager KPI payloads except for minimum operational status; expose detailed personal history only to the employee and explicitly authorized roles.
10. No automatic penalties, wage deductions, lateness labels, employee scoring or external notifications.

## Minimal versioned event envelope

```json
{
  "event_type": "time.employee_break_interrupted.v1",
  "event_id": "synthetic-event-id",
  "venue_id": "server-resolved-venue",
  "attendance_session_id": "synthetic-session-id",
  "break_episode_id": "synthetic-break-id",
  "occurred_at": "2026-12-29T17:15:00Z",
  "recorded_at": "2026-12-29T17:15:00Z",
  "source": "venue_kiosk",
  "reason_code": "SERVICE_RECALL",
  "idempotency_key": "synthetic-idempotency-key"
}
```

The envelope is illustrative only. Do not accept client-supplied `venue_id`, `occurred_at`, `recorded_at`, actor identity or authorization claims as trusted values.

## Focused acceptance tests required before implementation

- Start -> interrupt -> resume -> end produces two uninterrupted segments and one visible interruption.
- Start -> interrupt -> end leaves the interruption explicit and does not count it as uninterrupted break.
- Duplicate event replay does not add duration or audit rows.
- Two concurrent break-start requests create exactly one open break episode.
- Resume without interruption, double end, second start, or event after clock-out is rejected without partial writes.
- Cross-venue, revoked-kiosk and offboarded-employee attempts fail closed without leaking record existence.
- A client-supplied timestamp or venue override is ignored/rejected; stored timestamps and venue come from trusted server context.
- Failed audit/outbox write rolls back the break event.
- Employee A cannot read or correct employee B's break; manager without review capability cannot approve.
- Self-review is denied; rejected corrections preserve original history and record reviewer reason.
- DST display round-trip preserves the UTC instant and venue-local representation.
- No API or UI path enables mobile punches, payroll export, automatic sanctions or external communication.

## Legal and operational guardrails

The Belgian FPS Employment explains that a break is required when work exceeds six hours, while the duration and conditions are set by applicable sector/company collective agreement or, absent those, a supplementary statutory rule applies. The FPS also describes daily rest and sectoral/other derogations. This is not a universal rule engine: validate the actual joint committee, collective agreement, work regulations and worker category before configuring any automated compliance result.

References reviewed 2026-12-29:
- https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/rusttijden
- https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and?id=39869
- https://www.sirs.belgique.be/sites/default/files/Downloads/04_Guide%20Social%20Sectoriel%20Horeca%202023.pdf

This increment defines auditable product semantics only. It does not certify compliance, activate a time-tracking service, create live staff data, or authorize deployment.
