# 2026-12-24 — Availability request self-review guard resolution

## Scope

One focused workforce-foundation checkpoint: reconcile the 2026-12-23 self-review gap note against the current `develop` implementation and its regression tests. No runtime behavior is changed in this increment.

## Verified current source

- `backend/availability_request_store.py`: `transition_request` now rejects `accepted` and `declined` when `event.actor_id == event.staff_id`, before opening the transaction. It deliberately keeps `withdrawn` separate.
- `backend/test_availability_request_store.py`: `test_request_owner_cannot_accept_or_decline_and_state_is_unchanged` covers both terminal decisions and verifies the request remains pending at revision 1 with no extra audit row. `test_employee_withdrawal_uses_same_atomic_transition_gate` preserves withdrawal.
- The transition continues to use `BEGIN IMMEDIATE`, venue/request ownership checks, expected-revision compare-and-swap, event replay detection and atomic audit append/rollback.

## Resolution

The narrow persistence-level self-review gap recorded in `architecture/2026-12-23-availability-self-review-gap.md` is resolved in the current source and has focused regression coverage. The older gap note should be read as historical diagnosis, not current status.

This is defense in depth, not the complete authorization boundary. The caller must still derive actor and venue from the authenticated principal and enforce active venue membership plus the explicit manager review capability. A caller-supplied actor identifier or role label is not authorization.

## Verification limits

Source and test contents were inspected on `develop`. No local Python runtime or GitHub Actions run result was available in this execution, so no test command or passing test result is claimed here. The checked-in test specifically covers the unchanged state and audit count for self-review rejection; CI remains the executable verification gate.

Synthetic records only. No HTTP exposure, employee notifications, payroll actions, deployment, external integration or spending. `main` is not modified.
