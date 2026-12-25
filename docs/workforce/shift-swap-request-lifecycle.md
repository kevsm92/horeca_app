# Workforce increment: auditable shift-swap request lifecycle

**Date:** 2026-12-25  
**Status:** architecture proposal only; implementation and tests not verified  
**Scope:** one employee-initiated request to exchange or offer an assigned shift, with manager approval. This is separate from availability preferences and does not change published rosters automatically.

## Why this slice

The workforce roadmap requires shift swaps and availability workflows. A swap-request aggregate is a useful next increment after venue role grants, availability lifecycle work, and shift/break domain safeguards. It creates a reviewable workflow without granting employees direct roster-write authority.

## Domain contract

A request has:
- immutable `request_id`, `venue_id`, `source_shift_id`, `requester_employee_id`, `created_at`;
- optional `target_shift_id` and `target_employee_id` for a proposed direct exchange;
- a reason code from a small non-sensitive allowlist (optional free text should be omitted);
- `status`: `pending`, `accepted_by_peer` (if a peer is involved), `approved`, `declined`, `withdrawn`, or `expired`;
- monotonic `revision`, plus append-only transition events recording actor, capability, timestamp and prior/new status.

Do not store health details, personal circumstances, or disciplinary interpretations in swap requests.

## Allowed transitions

- Requester creates a pending request only for a shift they own in the same venue.
- Requester may withdraw their own pending request; withdrawal is not deletion.
- A proposed peer must explicitly accept before manager review. Peer acceptance is not manager approval.
- A venue manager with an explicit roster-review capability may approve or decline.
- Approval is conditional on a separate transactional roster operation succeeding; the request must not itself mutate shift assignments.
- Stale revisions, duplicate transitions, self-review, cross-venue actors, inactive memberships, and unauthorized transitions fail closed.
- Expiry is an explicit system transition with provenance, not silent row deletion.

## Approval-time roster invariants

In one database transaction, re-read both shifts and their revisions; verify both remain published/eligible, both belong to the same venue, neither has already been reassigned, and the proposed result has no employee overlap or venue-defined rest-rule violation. Check station/role eligibility and required coverage. Reject the entire operation on any conflict. Use a unique idempotency key for the approval command and append the roster revision and audit event atomically. Do not silently overwrite a newer roster.

A single-shift offer (no target shift) requires an explicitly identified eligible recipient and the same approval-time checks. Do not infer consent from silence.

## Authorization and privacy

Derive venue and actor identity from the authenticated server-side principal, never request JSON. Enforce active venue membership and capabilities at every service boundary. Employees can read only requests they participate in; managers can read only their authorized venue. Do not expose HR-only information. No external email, push, SMS, or customer-facing notifications: any future notification adapter must remain simulated until separately authorized.

## Minimum focused tests before implementation can be considered complete

1. Owner creates request for own shift; foreign-venue or non-owner creation is rejected.
2. Peer acceptance is required where a peer is named; silence never counts as consent.
3. Requester withdrawal is allowed only while pending and is append-only.
4. Self-approval, unauthorized manager, inactive membership, and cross-venue approval fail.
5. Stale request or roster revision is rejected without changing either shift.
6. Two concurrent approvals cannot double-assign a shift; exactly one succeeds.
7. Overlap, role/station ineligibility, and configured rest/coverage constraints reject atomically.
8. Idempotent retry returns the original outcome and does not duplicate audit events.
9. Declined, withdrawn, expired, and approved requests remain historically queryable.
10. No notification, payroll, attendance punch, or real employee data side effect occurs.

## Integration sequence

1. Inspect the current shift/roster store and service APIs; map existing revision and audit conventions before adding types.
2. Implement pure transition policy and tests.
3. Add transactional persistence and concurrency/idempotency tests.
4. Add manager/employee read and command routes only after confirming the existing authenticated Python route stack, server-derived venue context, CSRF protections, and RBAC.
5. Add UI only in the separately owned frontend workflow, consuming the versioned Python contract.

## Explicit non-goals

No mobile clock-in/out, no schedule mutation by employee, no automated sanctions or employee scoring, no inferred attendance, no live communications, no payroll export, no external service, and no deployment.

## Verification limitation for this increment

The GitHub connector did not provide a checked-out source tree or usable file-level view of the existing roster/shift implementation. The PR creation response identified its `develop` base as `dce69422ad93946f2a4497c24a53329df5e40726`; this pins the proposal to that base but does not verify application internals. This document is a standalone architecture increment only. No application source was changed, no test execution is claimed, and the feature is not implemented. Inspect the current `develop` tree and existing roster/shift revision and audit code before implementation.
