# Staff availability requests — bounded domain increment

**Date:** 2026-12-21  
**Status:** Architecture increment; implementation remains pending  
**Scope:** Employee-submitted availability windows for future roster planning. This is separate from manager roster publication and from attendance/punch records.

## Purpose

Let a fictional staff member state when they are available or unavailable for future scheduling. Availability is a planning input, not a shift, attendance event, leave approval, or performance signal.

## Minimal domain contract

A request belongs to exactly one venue and one staff identity:

- `id`: opaque stable identifier
- `venue_id`: resolved by the authenticated server context; never accepted as an authority-bearing client field
- `staff_id`: resolved from the authenticated employee principal for self-service writes
- `starts_at`, `ends_at`: timezone-aware instants; require `starts_at < ends_at`
- `kind`: `available` or `unavailable`
- `status`: `submitted`, `accepted`, `declined`, `withdrawn`
- `created_at`, `updated_at`: server timestamps
- `decision_actor_id`, `decision_at`, `decision_note`: nullable manager decision provenance; notes must not solicit medical details

Do not add diagnosis, reason-for-sickness, inferred preferences, location tracking, or employee scoring fields.

## State transitions

`submitted -> accepted | declined | withdrawn`

Only the submitting employee may withdraw their own pending request. A manager with an explicit venue-scoped roster-management grant may accept or decline a submitted request. Terminal decisions are immutable; a changed preference is a new request, preserving history. A manager decision must not silently rewrite an already published shift. Any resulting roster edit uses the existing roster revision/conflict workflow and a separate employee-visible change record.

## Validation and scheduling semantics

1. Reject naive timestamps; normalize comparisons to UTC while retaining the venue timezone for display and calendar boundaries.
2. Reject zero/negative intervals and malformed identifiers.
3. Overlapping availability windows of the same kind may be stored independently initially; do not silently merge employee intent.
4. Requests do not create, modify, or cancel shifts and never establish clock-in/presence.
5. A manager may use accepted availability as a planning constraint, but staffing coverage and legal rest/working-time checks remain separate validations.
6. Cross-midnight intervals are valid when the end instant is later than the start instant.
7. Do not infer availability from historical attendance, task completion, or health/absence records.

## Authorization and privacy gates

- Employee reads and writes are restricted to their own staff identity, derived from the authenticated principal.
- Manager reads/decisions require a venue-scoped roster permission.
- Venue scope is resolved server-side; reject cross-venue identifiers even if guessed.
- Return only the minimum fields needed for roster planning.
- Record actor and server timestamp for submission, withdrawal, and manager decision.
- Employee-facing history must show the decision and allow correction through a new request.
- No external notification is sent; any future notification adapter must remain a mock until separately approved.
- This contract is not permission to expose an unauthenticated API or use real staff data.

## Focused acceptance-test matrix (implementation required)

| Case | Expected result |
|---|---|
| Employee submits valid future availability | Stored as submitted under server-derived venue and own staff ID |
| Client supplies another staff or venue ID | Ignored for authority or rejected; never changes scope |
| Employee reads another employee's request | Forbidden/not found without leaking existence |
| Manager without roster grant decides request | Forbidden |
| Authorized manager accepts/declines submitted request | Decision actor and server timestamp recorded |
| Employee withdraws own pending request | Withdrawn; prior submission provenance retained |
| Employee withdraws another person's request | Forbidden |
| Decision attempted twice or after terminal state | Conflict; original decision unchanged |
| Naive timestamp, invalid interval, or malformed status | Validation error; no write |
| Cross-midnight interval with valid instants | Accepted |
| Accepted request overlaps a published shift | No automatic shift mutation; roster conflict workflow required |
| Request from another venue | Isolated; no cross-tenant read or write |

## Delivery boundary and next dependency

This document is a design artifact only. The repository's README describes an operational KPI slice as framework-neutral and explicitly says authenticated HTTP exposure, RBAC, venue resolution, and live adapters remain release-gated. Before implementing this contract, inspect the actual develop tree and identify the existing staff identity, authentication principal, venue resolver, and roster permission primitives. Reuse those primitives; do not create a parallel identity or authorization system. Add SQLite persistence and focused tests only after those dependencies are verified.

Synthetic fixtures only. No payroll output, mobile punches, external messages, paid services, deployment, or production data.
