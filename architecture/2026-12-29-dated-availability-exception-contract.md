# 2026-12-29 — Dated staff availability exceptions

## Milestone and verified baseline

This increment defines a distinct employee-facing workflow for one-off availability changes, without repeating the existing recurring weekly availability validator.

Verified at `develop` head `26b1fa62e52f120a549c1740a44dced420ccd510`:
- `horeca_ops/staff_availability.py` validates recurring Monday–Sunday local wall-clock windows, rejects overnight windows and overlapping windows, and returns a sorted immutable tuple.
- `tests/test_staff_availability.py` covers weekday bounds, timezone-naive wall-clock inputs, overlap, adjacency and input types.
- Existing workforce work includes employee availability and shift-swap contracts. A dated exception request is not yet represented by the recurring-window model.

## Domain boundary

A dated exception is a request to amend one employee's availability for a finite calendar date or date interval. It is not a shift swap, leave/absence record, attendance event, roster edit, or manager decision.

Proposed immutable request fields:
- `request_id`, `venue_id`, `staff_id`: stable identifiers; venue and staff ownership are resolved from the authenticated principal/server-side membership, never trusted from the request body.
- `start_date`, `end_date`: inclusive ISO calendar dates in the venue's configured IANA timezone; reject end-before-start.
- `availability_kind`: constrained enum `UNAVAILABLE` or `AVAILABLE`; avoid free-form medical or personal reasons.
- `local_start`, `local_end`: optional paired wall-clock values for partial-day exceptions. Both absent means whole venue-local calendar days. Require both together, start < end, and reject timezone offsets on these wall-clock fields.
- `status`: `PENDING`, `APPROVED`, `REJECTED`, `WITHDRAWN`.
- `created_at`, `updated_at`: timezone-aware instants; updated instant cannot precede creation.
- `decision_actor_id`, `decision_at`, `decision_note_code`: present only for a manager decision; use a constrained reason code, not sensitive free text.

## Transition and authorization rules

1. An employee may create an exception only for their own staff identity and venue, and may withdraw only their own pending request.
2. A manager with explicit venue-scoped roster permission may approve or reject a pending request. Employee self-approval is forbidden.
3. Terminal requests cannot be reopened; a changed request is a new request linked by a non-sensitive supersedes reference.
4. Approval records a roster constraint but does not silently rewrite recurring availability, create/delete a shift, mark attendance, or guarantee a requested schedule.
5. The roster publisher must re-evaluate approved exceptions against the expected roster revision and current shift assignments. A conflicting published shift requires an explicit manager resolution and employee-visible audit record; do not silently cancel or move shifts.
6. Requests are evaluated by venue-local dates. Convert partial-day intervals to timezone-aware instants only at a boundary that explicitly resolves ambiguous/nonexistent DST local times. Never assume a fixed UTC offset.
7. Keep request history append-only or revisioned. Corrections preserve original requester, decision actor, timestamps and prior state.

## Privacy and employee safeguards

- No diagnosis, health details, pregnancy, family details or narrative explanation is required or collected.
- If an absence is later recorded, keep the separately authorized absence category/date workflow distinct; do not infer a medical reason from an availability exception.
- No automatic penalties, attendance flags, wage deductions, productivity scoring or disciplinary action.
- Employee can read their own requests and decisions; managers can read only the venue scope they are authorized to manage.
- No email, SMS, push notification or other external communication is triggered. A later in-app notification must be separately authorized and privacy-reviewed.

## Focused implementation tests required

- Reject invalid/reversed dates, partial local-time pairs, equal/reversed times, timezone-aware wall-clock values and malformed identifiers.
- Test full-day and partial-day requests spanning month/year boundaries.
- Test venue timezone resolution around both Brussels DST transitions; ambiguous/nonexistent local times must require explicit disambiguation.
- Employee A cannot create, read, withdraw or mutate employee B's request; cross-venue manager cannot decide it.
- Employee cannot approve/reject; manager cannot decide a withdrawn/decided request.
- Backdated state transitions and terminal-state reopening fail.
- Approval does not mutate recurring weekly windows or roster assignments.
- Roster publication detects an approved exception conflict using expected revision and returns a reviewable conflict, not a silent mutation.
- No sensitive free-text fields or external notification side effects are persisted.

## Execution status and next dependency

Documentation-only architecture increment. No executable source or tests changed in this run; no test pass is claimed. Implementation should be a separate bounded follow-up after the existing Python test-collection/import-root blocker is cleared, with domain tests first and venue-scoped persistence/RBAC tests before any HTTP exposure. Preserve the kiosk-only attendance boundary, synthetic data, zero additional spend and the existing CSRF/session/tenant-isolation release gates.
