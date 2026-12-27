# Workforce availability request contract (design increment)

Status: proposed domain contract; not an enabled HTTP endpoint. All examples and identifiers are fictional.

## Scope

Allow a worker to submit, amend, or withdraw an availability preference for a date range. A preference is input to manager scheduling, not a shift, an approved leave request, a clock event, or a guarantee that a shift will not be assigned. The manager roster remains authoritative.

## Record

- `request_id`: server-generated opaque identifier.
- `venue_id`: resolved from the authenticated staff membership on the server; never accepted as an authority-bearing client field.
- `staff_id`: resolved from the authenticated principal for self-service writes. A manager may act for another worker only through a separately authorized, audited workflow.
- `start_at`, `end_at`: timezone-aware instants; require `start_at < end_at`. Persist UTC instants and the venue IANA timezone used for display and calendar interpretation.
- `kind`: `available` or `unavailable`; no medical or explanatory free-text field.
- `status`: `pending`, `accepted`, `declined`, or `withdrawn`.
- `created_at`, `updated_at`: server-generated, timezone-aware timestamps.
- `revision`: monotonically increasing integer for optimistic concurrency.
- `reviewed_by`, `reviewed_at`: nullable manager provenance; required when status becomes accepted or declined.

## Invariants and authorization

1. A worker can read and mutate only their own requests within the venue membership resolved from their authenticated session.
2. A manager with the venue roster-management permission can read requests for that venue and review pending requests. Cross-venue identifiers supplied by a caller must not widen scope.
3. A client-supplied `venue_id`, `staff_id`, status, reviewer, timestamps, or revision cannot override server-derived identity or workflow state.
4. Every update includes the expected revision. A stale revision returns a conflict and leaves the stored record unchanged.
5. Withdrawal is allowed only from `pending`; reviewed requests are immutable except through a separately audited manager correction.
6. Availability preferences do not silently modify published shifts. Any roster change uses the roster's own authorization, validation, publication and audit workflow.
7. Do not collect absence diagnosis, health details, or free-text reasons in this feature. A later absence workflow must be separately scoped and legally reviewed.
8. No mobile clock-in/out or attendance inference is introduced. Scheduled availability is not evidence of presence.

## Minimal test matrix before implementation is exposed

- Own-venue worker can create, list, revise and withdraw a pending request.
- Worker A cannot read or alter worker B's request, including by changing path identifiers.
- A worker or manager from venue A cannot access venue B records.
- Client attempts to set another staff/venue ID, review status, reviewer, or server timestamps are rejected or ignored by strict schema validation.
- Naive timestamps, reversed intervals, invalid kinds and unknown timezone identifiers are rejected.
- Concurrent updates with the same expected revision yield exactly one success; the other receives a conflict.
- A reviewed request cannot be withdrawn or silently rewritten.
- Manager review requires a venue-scoped roster-management permission and records reviewer/time.
- Availability changes do not mutate a shift or attendance record.
- Responses expose only the requesting worker's own records to staff; no health or unrelated HR fields are returned.

## Integration sequence

1. Implement persistence and domain validation using the repository's existing Python storage conventions.
2. Add focused unit tests for the invariants above.
3. Integrate with the authenticated Python API only after session authentication, server-side venue resolution, RBAC and CSRF/origin controls are verified.
4. Add a minimal employee portal read/write client only after the API contract and negative authorization tests pass.
5. Keep notifications offline/mock; do not contact staff.

## Compliance and privacy review gates

This is an operational preference record, not a legal determination about scheduling or leave. Before production use, validate the venue's applicable Belgian employment rules, sector collective agreement, work regulations, notice requirements and retention obligations. Provide clear worker transparency and an appropriate correction/appeal route. Apply purpose limitation, data minimization, access logging and a documented retention schedule; do not use preference data for employee scoring or automated discipline.

Reference points for review:
- Belgian Data Protection Authority, workplace organization and employee schedules: https://gegevensbeschermingsautoriteit.be/professioneel/thema-s/privacy-op-de-werkplek/gegevens-van-de-werknemers/werkorganisatie
- Belgian FPS Employment, working time and rest periods: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and?id=39869

No API, database migration, employee data, external notification, deployment or paid service is created by this design increment.
