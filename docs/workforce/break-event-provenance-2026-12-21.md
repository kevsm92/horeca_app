# Workforce foundation increment: break-event provenance

Date: 2026-12-21
Scope: one bounded domain contract for employee break tracking. This is a design artifact, not an implemented API or verified runtime feature.

## Decision

Represent a break as an append-only sequence of factual events attached to a venue-scoped work shift. Supported event kinds are `break_started` and `break_ended`. A current break state is a projection of those events, never an editable boolean supplied by a client.

Each event records:
- immutable event ID and shift ID;
- server-resolved venue ID and employee ID from the authenticated principal/shift relationship;
- event kind;
- server-recorded UTC instant and the venue timezone identifier captured for display/audit context;
- actor identity and actor role (employee self-service or authorized manager correction);
- source marker (approved kiosk or manager correction), plus correction reason and reference to the superseded/corrected event where applicable.

Do not accept a client timestamp as authoritative. Do not add mobile punch capability: physical attendance and break capture remain within the approved kiosk-only boundary. A manager correction appends a compensating/correction event with provenance; it never rewrites or deletes the original event.

## State invariants

1. A shift may have at most one active break.
2. A break end must match an active break on the same shift and venue.
3. Duplicate event IDs are idempotent; replaying the same event cannot create a second transition.
4. An end without a start is rejected and audited as a rejected operation, not silently repaired.
5. Cross-venue shift/event references are rejected even if identifiers are guessed.
6. Events must be ordered by server instant; concurrent transitions use a transaction and optimistic revision or equivalent serialization.
7. Open breaks remain explicitly open; the system must not invent an end time at shift close.
8. Corrections are visible to the affected employee and manager, with a dispute/correction path; no automatic wage deduction, penalty or disciplinary inference.

## Minimal acceptance tests for the eventual implementation

- start then end produces one closed interval;
- second start while active is rejected;
- end without active break is rejected;
- duplicate idempotency key does not duplicate an event;
- concurrent starts yield exactly one active break;
- wrong-venue shift and event access are denied;
- client-supplied historical/future timestamps are ignored or rejected;
- manager correction appends provenance and preserves original history;
- employee can read own break history but cannot read another employee's;
- open break is surfaced as unresolved, not auto-closed.

## Dependencies / release gates

This contract must be integrated with the verified shift model and authenticated Python service. Before implementation, inspect the current `develop` shift schema, transaction boundary, principal-to-venue resolution and existing audit conventions. No public endpoint is authorized until session security, CSRF/origin protection, RBAC, venue isolation, secret hygiene and negative tests pass.

Use fictional employees and shifts only. No payroll export, actual wage calculation, external notification, deployment or additional spend is in scope. Belgian working-time and sectoral break rules require current, venue/applicable-sector legal review before configuring thresholds or presenting compliance conclusions.