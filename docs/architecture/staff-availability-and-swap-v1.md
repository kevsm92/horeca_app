# Staff availability and shift-swap contract v1

Status: implementation contract; not an enabled API
Date: 2026-12-11
Branch: develop
Data: synthetic only

## Scope

This increment defines employee-submitted availability windows and proposed shift swaps. It does not publish a roster, change a shift, imply approval, or contact another employee. The scheduling service remains the sole authority for scheduled shifts. Attendance remains a separate append-only domain.

## Availability records

A submission is scoped by server-resolved business and venue and contains:
- stable request ID and employee reference;
- local date, start/end wall-clock time, and IANA venue timezone;
- explicit availability kind: AVAILABLE, UNAVAILABLE, or PREFERRED;
- optional employee-authored note with a strict length limit;
- submitted-at server timestamp, status, and revision.

Require end > start after resolving the local interval. Reject nonexistent local times during DST spring-forward. For ambiguous fall-back times, require an explicit UTC offset/fold choice. Store normalized UTC instants alongside the original timezone and wall-clock representation. Never infer availability from attendance, location, or surveillance.

Employees may read and amend their own pending submissions. Managers with roster-management capability may read venue submissions and mark them REVIEWED or DECLINED with actor, timestamp and reason. A review is not a shift assignment. Preserve prior revisions; do not overwrite history.

## Shift-swap proposal

A proposal references two existing shifts in the same venue and two eligible employees. Both employees must explicitly consent before manager review. Consent is revision-bound and expires when either referenced shift changes. A proposal remains PROPOSED until both consents are recorded; then it becomes AWAITING_MANAGER. Only an authorized manager can approve or decline.

Approval must execute atomically against the current roster revision and revalidate:
1. both shifts still exist, are published, and belong to the same venue;
2. neither shift has already been swapped/cancelled or changed since consent;
3. both employees are eligible for the role/station and venue;
4. no resulting overlap exists for either employee, including cross-midnight shifts;
5. configured minimum rest and working-time constraints are checked by a separately validated policy module.

If any check fails, leave both assignments unchanged and return a conflict requiring a new proposal. Never silently force a swap or treat silence as consent. Keep a complete append-only proposal/consent/review audit trail.

## Minimal API shape (future, authenticated)

- GET /api/v1/staff/me/availability
- POST /api/v1/staff/me/availability
- PATCH /api/v1/staff/me/availability/{request_id} with expected revision
- GET /api/v1/manager/availability?week=YYYY-MM-DD
- POST /api/v1/staff/me/shift-swap-proposals
- POST /api/v1/staff/me/shift-swap-proposals/{id}/consent
- POST /api/v1/manager/shift-swap-proposals/{id}/review

Venue identity is resolved from the authenticated principal, never a request parameter. Employee self-service is limited to the caller's own records. Manager reads and decisions require explicit venue-scoped capabilities. Mutations require CSRF protection when cookie-authenticated, idempotency keys, expected revisions and audit events. Do not expose these routes until the repository's HTTP authentication, CSRF, RBAC and tenant-isolation gates are implemented and tested.

## Focused acceptance matrix

- Employee A cannot read or alter Employee B's submission.
- Venue A manager cannot enumerate Venue B submissions or shifts.
- A manager without roster capability cannot review proposals.
- One missing employee consent prevents manager approval.
- A stale shift revision rejects approval without changing either shift.
- Overlap and cross-midnight overlap reject the swap atomically.
- DST gap is rejected; repeated local time requires explicit disambiguation.
- Duplicate submission/consent requests are idempotent.
- Decline and amendment preserve prior revisions and actor provenance.
- No availability record creates a shift, clock punch, payroll entry or external notification.

## Dependencies and non-goals

This contract depends on a verified persistent roster/shift model, employee identity mapping, venue-scoped authorization and transactional revision checks. The current repository README explicitly states that the operational statistics slice is framework-neutral and has no public HTTP endpoint; therefore this document does not claim an enabled API or integration. Belgian working-time/rest rules and applicable horeca collective agreements require current qualified review before policy enforcement. No automated penalties, wage deductions, employee scoring, payroll submission or real staff data are in scope.
