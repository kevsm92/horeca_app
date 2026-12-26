# Workforce feature slice — shift-swap requests (v1)

**Status:** architecture specification only; executable implementation and tests are not verified in the reachable repository snapshot.
**Date:** 2026-12-20
**Data policy:** fictional records only. No outbound notifications, payroll actions, or production employee data.

## Scope

Introduce a venue-scoped, employee-initiated shift-swap request. This is a request workflow, not an edit to the published roster. A request never changes either shift until a manager with roster-publish authority explicitly approves it and the roster revision is revalidated.

## Domain records

- `ShiftSwapRequest`: immutable request ID, venue ID, requester staff ID, source shift ID, proposed recipient staff ID (optional until nominated), proposed target shift ID (optional), status, created-at timestamp, last-transition timestamp, and optimistic version.
- `ShiftSwapDecision`: request ID, decision (approve/reject/withdraw), actor staff ID, timestamp, reason code, and roster revision observed. Append-only.
- Status values: `pending_recipient`, `pending_manager`, `approved`, `rejected`, `withdrawn`, `expired`, `conflicted`.

Do not store free-text medical or personal explanations. A short optional operational note must be access-controlled and must not be required to request a swap.

## State transitions

1. Requester creates a request for one of their own future, published shifts. Server derives venue and requester identity from the authenticated session.
2. If a recipient is nominated, that employee must explicitly accept before manager review. If no recipient is nominated, the request remains available to eligible same-venue staff through an authorized roster view; no employee is auto-assigned.
3. Requester may withdraw while pending. Recipient may decline their nomination. Both actions are append-only decisions.
4. A manager with explicit roster-approval permission may approve or reject. Approval rechecks, in one transaction, that both shifts remain published and future, both employees remain active in the venue, required role/station qualifications are met, neither employee has overlapping shifts, and the current roster revision matches the reviewed revision.
5. On successful approval only, update the affected assignments atomically and increment the roster revision. If any check fails, set `conflicted`; do not partially modify the roster.
6. Terminal states cannot be reopened or overwritten. A new request is required.

## Authorization and privacy

- Requester: create and view own requests; withdraw own pending requests.
- Nominated recipient: view the specific nomination and accept/decline it.
- Manager: view requests for authorized venue(s), decide pending requests, and see the minimum audit detail needed.
- Every query is scoped by server-resolved venue. Reject client-supplied venue IDs as authority.
- Never expose another venue's staff, shifts, or request existence. Return non-enumerating not-found responses for cross-venue IDs.
- Do not infer attendance from a roster or swap. Attendance remains sourced only from approved kiosk punch events.
- No automatic penalties, employee ranking, forced swaps, or external messages. Provide transparent status to involved employees through authenticated in-app reads.

## API contract proposal

All routes require an authenticated session and venue-scoped authorization; do not expose until those controls are implemented and tested.

- `POST /api/v1/shift-swap-requests`: source shift ID and optional recipient/target shift IDs; server sets requester, venue, status and timestamps.
- `GET /api/v1/shift-swap-requests`: returns only requests visible to the caller under the rules above; bounded pagination.
- `POST /api/v1/shift-swap-requests/{id}/recipient-decision`: accept or decline a nomination, with expected request version.
- `POST /api/v1/shift-swap-requests/{id}/withdraw`: requester-only withdrawal with expected version.
- `POST /api/v1/shift-swap-requests/{id}/manager-decision`: manager-only approve/reject, expected request version and expected roster revision.

Use stable opaque IDs, UTC timestamps plus the venue timezone identifier for display, integer revisions, and explicit status values. Never accept a client-supplied actor or venue identity.

## Required focused tests before implementation is considered complete

1. Cross-venue reads and mutations are denied without revealing resource existence.
2. Employees cannot request swaps for another employee's shift.
3. A nominated recipient must accept before manager approval.
4. Non-manager roles cannot approve; managers cannot approve outside their venue.
5. Concurrent decisions with the same request version yield exactly one successful transition.
6. Concurrent roster edits cause approval to conflict rather than overwrite newer assignments.
7. Overlap, inactive employee, missing qualification, past shift, or unpublished shift blocks approval atomically.
8. Failed approval leaves both assignments and roster revision unchanged.
9. Terminal requests cannot be mutated; withdrawal and decline are auditable.
10. No route sends email, SMS, push, payroll, or other external side effects.

## Dependencies and release gate

This slice depends on verified staff identities, published shifts, role/station qualifications, authenticated Python HTTP routes, server-derived venue context, roster revision checks, and append-only audit storage. Until each dependency and the tests above exist, keep this as a specification and do not claim a working shift-swap feature. This document does not authorize public deployment or real employee data.
