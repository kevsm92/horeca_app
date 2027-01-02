# Shift handover task-reference integrity — 2026-12-30

## Increment and verified starting point

This is a documentation-only architecture increment following the persistent handover store. The inspected `develop` head before this change was `93f009c26aa43c01d921b77aeed0e6fe4a8270cc`.

The current handover persistence stores `pending_task_ids_json` and the outgoing/incoming shift identifiers. Its insert path validates the handover envelope and uniqueness constraints, but does not resolve referenced task or shift records. The existing offline `prototypes/operational_task_ledger.py` has a venue/task composite key and an assignee/status field, but it is a separate prototype, not verified as the authoritative store used by `backend/staff_handover_store.py`. The current staff identity migration provides venue-scoped staff identity; no authoritative shift table was identified in the inspected migration set.

## Required next implementation contract

Do not add speculative foreign keys from the handover tables to the prototype ledger. First establish one authoritative, venue-scoped task and shift repository boundary. Then implement a single transaction that:

1. Resolves both shift IDs in the principal's server-derived venue and verifies that the outgoing and incoming staff IDs are the respective shift holders.
2. Resolves every pending task ID in that same venue. Reject duplicate IDs, missing tasks, completed/cancelled tasks, and tasks not assigned to the outgoing staff member.
3. Verifies that each task is eligible for handover at the selected station. If the task domain has no station field, do not invent one: require an explicit, reviewed station-to-task assignment relation before claiming station compatibility.
4. Inserts the handover only after all referenced records pass validation. Any failed reference aborts the whole transaction; no partial handover is written.
5. Uses composite venue keys for every lookup. Client-supplied venue IDs are never authority. A foreign-venue task/shift must be indistinguishable from a missing reference to an unauthorized caller.
6. Keeps the original pending-task ID list as a creation-time snapshot. Handover acknowledgement means the incoming employee received the list; it must not complete, reassign, reopen, or otherwise mutate any task.
7. At read time, if current task state is shown, resolve it independently and label it as current state. Distinguish a task completed after handover from a missing/unavailable task. Missing data must never be rendered as completed.
8. Preserve the append-only handover and acknowledgement ledgers. Corrections to task assignment or shift identity use their own authorized, audited domain workflows; they must not rewrite handover history.

## Minimal acceptance tests for the later code increment

- A handover with valid same-venue shifts and open tasks assigned to the outgoing employee is persisted atomically.
- Unknown task ID, completed task, wrong assignee, foreign-venue task, unknown shift, wrong shift holder, or mismatched venue causes rejection and leaves no handover row.
- A batch containing one valid and one invalid task writes no partial record.
- A task ID that exists in another venue is treated as unavailable to the caller, not disclosed.
- Repeated handover IDs and repeated task IDs remain rejected.
- Acknowledgement changes only the acknowledgement ledger; task status and assignee remain unchanged.
- Completing a task after handover does not retroactively change the creation-time snapshot or convert acknowledgement into proof of completion.
- A missing task during later display is surfaced as unavailable, never as completed.
- Existing manager/participant read authorization, active-account checks, timezone validation, append-only triggers and cross-venue denial continue to hold.
- Concurrent handover attempts for the same logical shift transition cannot create conflicting records; use an explicit uniqueness/idempotency key once the authoritative shift model is known.

## Privacy and operational boundaries

Keep the handover payload limited to station/shift identifiers, participant identifiers and task identifiers. Do not add free-text staff commentary, absence/health information, individual performance metrics or inferred attendance. Only managers and named participants should see the handover detail, under venue RBAC. An acknowledgement is receipt only—not evidence that cleaning, HACCP, maintenance or another physical check was performed.

The Belgian Data Protection Authority notes that work schedules and work-organisation data are personal data and that GDPR principles apply to workplace use. Access must therefore remain tied to a defined operational purpose and minimum necessary information: https://www.dataprotectionauthority.be/professioneel/thema-s/privacy-op-de-werkplek/gegevens-van-de-werknemers/werkorganisatie

## Verification status and blockers

This increment changes documentation only. The repository was inspected remotely; this run has no local checkout or executable Python test environment. No code tests, lint, migration execution or runtime verification are claimed. No code or schema was changed.

Implementation is blocked on identifying the authoritative shift and task repositories and their transaction boundary. Once that dependency is resolved, implement the validation in the store layer with the acceptance tests above. Keep the feature offline and synthetic until authenticated HTTP integration, venue RBAC and the relevant test gates are verified.

No external communications, payment activation, deployment, paid dependency, real staff data or other repository changes are involved.
