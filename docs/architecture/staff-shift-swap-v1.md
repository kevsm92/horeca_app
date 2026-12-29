# Staff shift-swap requests — domain contract v1

**Date:** 2026-12-29  
**Status:** implementation-ready design; no endpoint or workflow enabled  
**Branch:** develop  
**Fixtures:** synthetic only

## Scope

Allow two eligible staff members to request a voluntary exchange of already-published shifts, subject to manager approval and roster revalidation. A request never changes a published roster until the final approval transaction succeeds. This is not a time-punch feature: actual clock-in/out and breaks remain restricted to the venue-bound shared HORECA Time kiosk.

## Core records

- `shift_swap_requests`: opaque request ID, tenant/venue, requester staff ID, source shift ID and published-roster revision, target staff ID, optional target shift ID for a two-way exchange, state, created/updated UTC timestamps, idempotency key and request revision.
- `shift_swap_events`: append-only events for request, target response, manager decision, cancellation, expiry and conflict; each event records actor reference, venue, server timestamp, prior/new state, relevant roster revision and reason code.
- `shift_assignment_snapshots`: immutable before/after assignment references for an approved swap, linked to the roster revision and audit correlation ID.

Do not copy employee profile, contact, HR, health or payroll data into the request. The requester and target are opaque staff references resolved only by authorized venue-scoped services.

## Lifecycle

`PENDING_TARGET -> PENDING_MANAGER -> APPROVED | DECLINED | CANCELLED | EXPIRED | CONFLICTED`

1. Requester selects one of their future, published, swappable shifts and a target staff member (or a specific target shift for an exchange).
2. Server verifies current venue membership, active employment episodes, shift ownership, future shift state and request eligibility. The target receives an in-app pending request only; no email, SMS, push or external communication is sent.
3. Target explicitly accepts or declines. Acceptance means consent to manager review, not a roster change.
4. An authorized roster manager reviews the request. Before approval, the server re-reads both shifts and the current roster revision and validates both assignments atomically.
5. On success, assignments are updated in one transaction, a new roster revision is created, and before/after snapshots plus audit events are appended. Any failure leaves the published roster unchanged.
6. A request may be cancelled by its requester or target while pending. A terminal decision cannot be overwritten; a new request is required.

For a one-way shift transfer, the target must have no overlapping assignment and must be eligible for the shift's role/station. The policy must explicitly state whether the source employee becomes unassigned or whether a manager must assign cover; never infer or silently create cover. Two-way exchanges validate both resulting rosters.

## Concurrency and eligibility invariants

- Require expected shift and roster revisions on every mutation. Stale revisions return conflict.
- Use an idempotency key per actor/action; replay returns the original outcome.
- Lock or transactionally compare-and-swap all affected shift assignments and roster revision. Two simultaneous swaps involving the same shift cannot both succeed.
- Recheck overlapping shifts, minimum rest/working-time policy inputs, role/station eligibility, venue membership, shift cancellation and publication state immediately before commit.
- If a shift is edited, cancelled, reassigned or unpublished after request creation, mark the request `CONFLICTED` or require a fresh request; do not silently apply it to a changed shift.
- A swap never changes actual attendance, recorded breaks, time corrections, wages or payroll exports.
- No automatic approval based on silence, seniority, productivity, manager absence or inferred employee preference.

Working-time legality and collective-agreement checks must be configured and independently validated for the applicable Belgian venue/sector before they can block or permit real roster changes. Until then, surface policy uncertainty for human manager review rather than asserting legal compliance.

## Authorization and privacy

- Requester: create and view own requests; cancel own pending request.
- Target: view only requests addressed to them; accept or decline only while pending.
- Venue manager: read and decide requests only with explicit roster capability for the same venue.
- Default deny; derive tenant/venue from authenticated server-side principal. Never trust body-supplied tenant, requester or shift-owner IDs.
- Every actor must have an active venue-scoped identity and effective role grant at decision time. Suspension/offboarding revokes pending action rights.
- Keep reason codes bounded and non-sensitive. No health details, automated employee scores, penalties, wage deductions or intrusive monitoring.
- Do not expose routes until authentication, CSRF/origin protection, venue isolation, RBAC, transactional persistence and negative tests are verified.

## Future versioned API shape

- `POST /api/v1/staff/me/shift-swap-requests`
- `GET /api/v1/staff/me/shift-swap-requests`
- `POST /api/v1/staff/shift-swap-requests/{id}/respond`
- `POST /api/v1/staff/shift-swap-requests/{id}/cancel`
- `GET /api/v1/manager/shift-swap-requests?from=...&to=...`
- `POST /api/v1/manager/shift-swap-requests/{id}/review`

All mutations require idempotency and expected revisions, and must atomically append audit events with state changes.

## Focused acceptance tests before implementation

1. Requester cannot swap another employee's shift or target a shift in another venue.
2. Target cannot view or respond to a request addressed to another person.
3. Manager without roster capability or from another venue is denied.
4. Target decline/cancellation prevents manager approval.
5. Manager approval changes assignments only after target consent and all validations pass.
6. Stale roster/shift revision returns conflict and leaves assignments unchanged.
7. Concurrent swaps for the same shift yield at most one successful commit.
8. Overlap, role/station ineligibility, inactive staff, cancelled shift and changed shift ownership block approval.
9. One-way transfer follows explicit cover policy; it never invents a replacement employee.
10. Audit/transaction failure rolls back assignment changes and leaves no partial approval.
11. Idempotent replay does not duplicate assignment changes or audit events.
12. Approved swap creates a new roster revision and preserves the prior snapshot.
13. No attendance, break, payroll, wage or external notification side effect occurs.

## Dependencies and non-goals

Requires the Python roster persistence service, staff identity/venue grants, revision-checked roster mutation and append-only audit storage. This contract does not claim those dependencies are implemented or tested. No live staff records, mobile punches, payroll submissions, external messages, paid services or deployment are authorized.
