# Staff shift handover envelope — 2026-12-30

## Scope

This increment adds a small, framework-neutral Python domain slice for carrying
unfinished operational task identifiers from an outgoing staff member to the
named incoming staff member at the same venue and station.

## Behaviour and safeguards

- Only an authenticated, active venue manager/owner may prepare a handover.
- The two staff identifiers must differ; the task identifiers must be non-empty
  and unique. No free-text employee notes or personal details are stored.
- The incoming staff member must be authenticated, active, match the trusted
  venue and match the exact recipient identifier to acknowledge.
- Creation and acknowledgement timestamps must be timezone-aware. Acknowledgement
  cannot predate creation, and an acknowledged handover cannot be replayed.
- The transition returns a new immutable value; it does not mutate the pending
  handover object.
- Acknowledgement means receipt of the handover/task list only. It is not proof
  that a task, cleaning step, food-safety check or other physical operation was
  completed, and it does not infer attendance or performance.

## Boundaries and next dependencies

This is an offline domain primitive only. It does not persist handovers, emit
notifications, expose an HTTP endpoint, verify that referenced shifts or tasks
exist, or prove that either person attended the shift. A future integration must
load both shifts and task records from trusted venue-scoped storage, enforce
server-derived venue/RBAC, write creation and acknowledgement events to an
append-only audit trail, and expose the feature only through the authenticated
staff portal. No customer/staff production data or external communications are
used.
