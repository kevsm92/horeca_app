# 2026-12-20 — Break-correction persistence schema contract

**Milestone:** define the durable SQLite storage boundary for the already-specified manager-reviewed break-correction workflow.  
**Status:** schema design only. No migration, repository adapter, endpoint, or runtime test is claimed.

## Scope

This increment covers only persistence shape and database-enforced invariants for correction requests. It does not re-specify the request lifecycle, employee visibility, break interval projection, or kiosk punch contract.

## Proposed tables

### `workforce_break_correction`

| Column | Constraint / meaning |
|---|---|
| `request_id` | TEXT primary key; opaque, server-generated |
| `venue_id` | TEXT NOT NULL; server-derived tenant |
| `employee_id` | TEXT NOT NULL; venue membership subject |
| `shift_id` | TEXT NOT NULL; shift ownership verified by service and composite FK where available |
| `requester_principal_id` | TEXT NOT NULL |
| `status` | CHECK in `pending`, `approved`, `rejected`, `withdrawn` |
| `revision` | INTEGER NOT NULL CHECK (`revision` > 0) |
| `idempotency_key` | TEXT NOT NULL |
| `payload_digest` | TEXT NOT NULL; digest of canonical request payload, not a credential |
| `referenced_event_ids_json` | TEXT NOT NULL; canonical, bounded event-ID list |
| `proposed_effective_at_utc` | TEXT NULL; explicitly claimed time, never source-event time |
| `reason_code` | TEXT NOT NULL; allowlisted, non-sensitive vocabulary |
| `created_at_utc` | TEXT NOT NULL; server timestamp |
| `updated_at_utc` | TEXT NOT NULL; server timestamp |

Required uniqueness: `UNIQUE(venue_id, requester_principal_id, idempotency_key)`. On retry, compare the stored payload digest; same key/same digest returns the existing request, while same key/different digest is a conflict. Do not silently overwrite.

### `workforce_break_correction_event`

Append-only decision/provenance rows: `event_id` primary key, `venue_id`, `request_id`, `event_kind` (submitted/approved/rejected/withdrawn/applied), `from_status`, `to_status`, `from_revision`, `to_revision`, `actor_principal_id`, `recorded_at_utc`, and nullable `applied_break_event_id`. Add a foreign key to the request with venue included where the schema supports composite tenant keys. Enforce unique (`venue_id`, `request_id`, `to_revision`, `event_kind`) for state-transition event kinds so retries cannot duplicate a transition.

Never store free-form medical details, payroll values, penalty amounts, or arbitrary manager notes in this workflow. The proposed effective time is a claim for review, not proof.

## Required indexes and access pattern

- `(venue_id, status, created_at_utc, request_id)` for bounded pending-review queues.
- `(venue_id, employee_id, created_at_utc, request_id)` for an employee's own request history.
- `(venue_id, request_id, recorded_at_utc, event_id)` for chronological provenance.
- Every lookup/update must include the server-resolved `venue_id`; opaque IDs are not authorization.

## Atomic transition protocol

Within one SQLite transaction on one connection:

1. Resolve the request with both `request_id` and authenticated venue.
2. Perform a conditional update requiring expected revision and current status. Increment revision exactly once and set decision actor/time from the server.
3. Require exactly one affected row. Zero rows means stale, terminal, or not visible; append no event.
4. Insert the matching append-only event in the same transaction.
5. For approval only, append a separate correction event to the attendance event stream, referencing original event IDs and request ID; do not mutate source break events.
6. Commit. Any failure in steps 2–5 rolls back all writes.

Use foreign keys and CHECK/UNIQUE constraints as defense in depth. Application checks alone are insufficient for duplicate idempotency keys or transition races. A correction must never create a second active break interval or silently close an open interval; the existing break projection's validation remains authoritative.

## Migration and test gate

Before a migration is authored, inspect the actual SQLite connection factory, migration ordering, principal/venue membership schema, attendance event keys, and test import convention. Do not invent parallel identity or shift tables.

Minimum focused tests for the eventual adapter:
- same-venue idempotent retry returns one request and one submission event;
- key reuse with a different payload digest conflicts;
- foreign-venue request IDs are non-enumerable and cannot mutate;
- stale revision and terminal-state updates write no event;
- concurrent decisions produce one transition and one applied correction at most;
- audit/event insert failure rolls back the request update;
- original attendance events remain byte-for-byte unchanged;
- composite tenant references reject cross-venue employee/shift/event links;
- employee history query returns only own requests; manager queue requires explicit permission;
- no correction changes payroll, wages, or a disciplinary state.

## Dependency and safety boundary

This schema cannot be safely implemented until the repository's actual persistence adapter and authenticated Python principal binding are verified. No public API should expose it before session, CSRF/origin defense, venue isolation and role authorization are demonstrated. Use fictional staff and shifts only. No mobile punches, payroll export, wage adjustment, automatic penalty, external notification, deployment, paid service, or production data.
