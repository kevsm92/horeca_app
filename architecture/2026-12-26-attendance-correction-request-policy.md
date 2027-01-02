# 2026-12-26 — Employee attendance correction request policy

## Scope
A bounded pure-Python domain increment lets an authenticated employee propose a correction to one immutable kiosk attendance event. It complements (but does not duplicate) the employee attendance self-read projection and the existing break-specific correction helper.

## Contract and safeguards
- Venue, employee and actor identities come only from the trusted authenticated principal; the referenced event must match both venue and employee.
- Only clock-in, clock-out, break-start and break-end events are eligible.
- Requests carry a controlled reason code, proposed timezone-aware instant, server-supplied submission instant, stable request ID and `pending_review` state.
- A proposal can refer to an earlier instant; this is not backdating the source record. The original punch remains immutable and the proposal is visibly separate.
- No free-text explanation, diagnosis, medical evidence, device identifier, pay instruction or employee score is accepted or emitted.
- The submission audit event records actor, venue, employee, action and server timestamp.
- No self-approval or manager decision is performed in this increment.

## Persistence/integration gates
The calling service must atomically persist the request and audit event, enforce uniqueness for one active request per source event (venue-scoped), use an optimistic revision on manager decisions, and expose employee self-read plus a separately authorized manager review queue only behind verified session, CSRF/origin, RBAC and tenant-isolation controls. Approved corrections must create a separate adjustment linked to a manager decision; never update the source event. Employee appeal and correction dispute pathways must remain available. Synthetic fixtures only.

## Verification
`python -m unittest -v backend.test_attendance_correction_requests` — 8 tests cover pending state, immutable source, authentication, trusted identity, cross-venue/employee denial, allowlisted reasons, event type validation, timezone-aware timestamps, and audit provenance.
