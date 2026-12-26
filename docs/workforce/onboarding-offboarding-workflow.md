# Workforce foundation: onboarding and offboarding workflow

**Status:** architecture increment; no workflow code or HTTP route is claimed.  
**Date:** 2026-12-16  
**Branch:** `develop`  
**Fixtures:** synthetic only; no invitations or external communications.

## Purpose

Specify a controlled venue-membership lifecycle that builds on `staff-identity-boundary.md` without duplicating its identity fields or role-grant model. This increment focuses on the operational workflow, idempotency, and safe handling of partial offboarding.

## Workflow records

Keep workflow state separate from the staff identity:

- `workflow_id`: opaque identifier.
- `venue_id`: server-resolved tenant.
- `staff_id`: target membership in that venue.
- `kind`: `onboarding` or `offboarding`.
- `state`: `draft`, `pending_approval`, `approved`, `executing`, `completed`, `cancelled`, or `blocked`.
- `revision`: monotonically increasing integer for compare-and-swap updates.
- `requested_by`, `approved_by`: actor identifiers; approval must be distinct from requester for consequential access removal/activation.
- `created_at`, `updated_at`, `completed_at`: server-generated timezone-aware timestamps.
- `reason_code`: allowlisted operational reason; free-text HR narratives are excluded.

A workflow has append-only step events recording actor, action, timestamp, previous/new state, revision, and a minimal outcome code. Do not copy credentials, private HR notes, health details, or personal contact data into workflow events.

## Onboarding sequence

1. A manager with same-venue `staff.invite` capability creates a draft membership/workflow using a synthetic or approved minimum profile.
2. A second authorized manager approves activation; self-approval is not permitted.
3. The workflow provisions a venue membership in `invited` state and an unprivileged pending principal link. It does not create or transmit credentials.
4. A separately implemented, security-reviewed identity process may later establish the principal binding.
5. Membership becomes `active` only after that process confirms the principal and the approval is still current.
6. Initial role grants are explicit, least-privilege, venue-scoped and separately audited.

Until a secure identity provider/session implementation exists, step 4-5 remain blocked. Never represent a draft or invitation as an active worker.

## Offboarding sequence

1. A manager requests offboarding; reason is an allowlisted code.
2. An authorized second manager approves, except a separately documented emergency suspension path.
3. In one transaction, mark membership `offboarded`, revoke all active venue role grants, increment the membership revision, and enqueue session revocation in a durable local outbox.
4. If session revocation cannot be confirmed, fail closed: deny the membership at authorization time immediately and mark the workflow `blocked` until revocation reconciliation succeeds.
5. Preserve historical shift, attendance, break, and task attribution; do not delete or rewrite historical actor IDs.
6. Complete only when the membership is denied and all known sessions/grants are revoked or expired under verified policy.

No automatic deletion of records is specified. Retention and erasure rules require a separately approved Belgian employment/GDPR schedule and legal basis.

## Concurrency and idempotency

- Every transition supplies the expected `revision`; stale revisions return a conflict and do not mutate state.
- A unique idempotency key is scoped to venue, workflow, and operation. Replays return the original result and do not duplicate events or outbox messages.
- Enforce one active onboarding/offboarding workflow of the same kind per staff membership.
- Use a transaction for state change plus audit event plus outbox enqueue.
- Outbox delivery is at-least-once; consumers must deduplicate by immutable event ID.
- No workflow transition accepts client-supplied actor, venue, or timestamp as authoritative.

## Minimum focused tests

1. Cross-venue manager cannot create, approve, inspect, or execute a workflow.
2. Employee cannot approve their own onboarding or initiate another person's offboarding.
3. Duplicate approval/execution requests are idempotent.
4. Two concurrent approvals using the same revision produce one winner; the stale request conflicts.
5. Offboarding immediately denies authorization even when session revocation delivery is delayed.
6. A failed revocation remains `blocked`; it cannot be marked `completed` by a client.
7. Historical attendance/task actor references remain unchanged after offboarding.
8. Workflow events contain no credentials, health details, pay data, or unnecessary personal information.
9. A pending identity-provider step cannot silently activate a membership.
10. Timestamps are server-generated and timezone-aware.

## Implementation gate and next dependency

The repository's reachable README says the operational KPI slice is framework-neutral and has no public HTTP endpoint; the existing identity-boundary design also makes HTTP/auth implementation a release gate. Before code is added, inspect the complete `develop` tree and verify the actual Python transaction layer, principal/session model, venue resolver, role checks, and outbox support. Then implement the state machine in the existing Python domain/storage layer with the tests above. No credentials, real invitations, communications, production data, or deployment are authorized by this specification.
