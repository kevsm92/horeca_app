# Workforce foundation: employee availability requests

Status: design increment only; not an enabled workflow.
Date: 2026-12-17
Scope: employee-submitted recurring availability and dated unavailability, for manager consideration when drafting a roster.

## Why this slice
The weekly roster is currently a fictional frontend snapshot. The inspected Python package exposes a framework-neutral operational KPI aggregator, while the repository README explicitly says there is no public HTTP endpoint and authentication, RBAC, venue resolution and live adapters remain release-gated. A self-service request domain can be specified now without pretending that an authenticated employee portal exists.

## Domain contract
An availability request is a staff-authored preference, not a shift, attendance event, leave entitlement, or approved absence.

Required fields:
- `request_id`: server-generated opaque identifier.
- `venue_id`: derived from the authenticated staff membership; never accepted as an authority-bearing client field.
- `staff_id`: derived from the authenticated subject's active venue membership.
- `kind`: `recurring_preference` or `dated_unavailability`.
- `effective_from`, optional `effective_until`: ISO calendar dates in the venue's configured timezone.
- `weekday`: ISO weekday 1–7 for recurring preferences; absent for dated requests.
- `start_local`, `end_local`: optional local wall-clock times; both absent means whole-day preference/unavailability. End earlier than start denotes a cross-midnight interval, not a negative duration.
- `status`: `pending`, `accepted`, `declined`, `withdrawn`.
- `created_at`, `updated_at`: server-generated timezone-aware instants.
- `revision`: monotonically increasing integer for optimistic concurrency.
- `decision_by`, `decision_at`, `decision_note`: manager provenance; note optional and must not solicit health details.

## State and invariants
1. Staff may create requests only for their own active membership and venue.
2. Staff may withdraw only their own pending request; a manager with the appropriate roster permission may decide pending requests.
3. Decisions require the expected revision. A stale revision returns a conflict and must not overwrite a newer decision.
4. Terminal decisions are not silently rewritten. A correction is a new revisioned action with actor, timestamp and reason, preserving the previous decision in an append-only audit trail.
5. Availability is advisory input to roster planning. It never creates or edits a shift, clocks a person in, approves leave, or changes pay.
6. Do not collect diagnosis, medical documents, protected characteristics, or narrative explanations. If a separate lawful absence workflow is later required, keep its restricted data model and permissions distinct.
7. Cross-midnight intervals must be interpreted using the venue timezone and explicit calendar date; ambiguous/nonexistent DST wall times require a deterministic validation error or an explicit offset chosen by the user.
8. Requests are excluded from public/customer APIs and from employee-to-employee reads.

## Proposed authorization matrix
| Action | Staff | Roster manager |
|---|---|---|
| Create request | Own membership | Not on behalf of staff by default |
| Read request | Own requests | Same venue only |
| Withdraw | Own pending request | No silent withdrawal |
| Accept/decline | No | Same venue, explicit roster permission |
| Audit history | Own action history only | Same venue, authorized management scope |

Every query must bind venue scope from server-side membership resolution. A request body or query-string venue identifier must never broaden access. Unknown, cross-venue and non-member identifiers should have indistinguishable not-found behavior where appropriate.

## Persistence and API boundary (future implementation)
Use the existing Python persistence conventions after inspecting the complete develop tree. Store dates/times as validated ISO values and decision instants as UTC-aware timestamps; retain the venue timezone identifier for interpretation. Add an index on (venue_id, staff_id, status) and an index supporting manager pending queues. Do not introduce a new framework or external service.

Candidate authenticated routes, only after the session/RBAC foundation is verified:
- `POST /api/v1/me/availability-requests`
- `GET /api/v1/me/availability-requests`
- `POST /api/v1/me/availability-requests/{id}/withdraw`
- `GET /api/v1/manager/availability-requests?status=pending`
- `POST /api/v1/manager/availability-requests/{id}/decision`

All routes require authenticated sessions, CSRF protection for state changes, server-derived venue membership, explicit staff/manager permissions, input validation, and audit provenance. No unauthenticated or public endpoint is authorized by this specification.

## Focused acceptance tests required before implementation is considered complete
- Staff A cannot create, read, withdraw or infer Staff B's request.
- A manager from venue B cannot read or decide a venue A request.
- Client-supplied venue/staff identifiers cannot override authenticated membership.
- Two decisions using the same revision: first succeeds; second conflicts without overwriting history.
- Staff cannot decide their own request unless separately authorized by an explicit policy.
- Withdrawn/decided requests cannot be silently mutated.
- Cross-midnight intervals and DST gap/fold cases are deterministic in the venue timezone.
- No request creates a shift, punch, leave approval, payroll change or notification.
- Audit history records actor, action, revision and server timestamp; it is append-only.
- Empty, pending, accepted, declined and withdrawn states remain distinguishable.

## Delivery gate and limitations
This document is not an implementation, legal determination, employee portal, or authorization grant. The accessible repository evidence did not include a complete source tree, executable environment, session/RBAC implementation, or test runner configuration. Therefore no runtime tests can honestly be reported for this increment. Implement only after those dependencies are inspected and the existing Python storage conventions are verified. Use synthetic staff fixtures exclusively. No external communications, deployment, payroll, or paid services.
