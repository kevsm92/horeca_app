# Weekly roster snapshot contract — 2026-12-01

Scope: offline Python/SQLite weekly roster read/write prerequisite for issue #4. This is a specification only; it is **not** an authenticated HTTP implementation.

- Key each roster by server-derived `venue_id` and ISO Monday `week_start`. Never accept venue scope from an untrusted request body.
- Store a monotonic integer `revision` and nullable `published_revision`. Draft replacement uses one SQLite transaction with compare-and-swap `UPDATE ... WHERE revision = expected_revision`; return conflict on stale revision and preserve previous shifts.
- Shifts require a stable venue-scoped ID, fictional staff ID, station, offset-aware start/end instants, and start within the requested Brussels-local week. Reject duplicate IDs, naive timestamps, reversed intervals, and invalid weeks.
- A roster snapshot is **scheduled work**, never evidence of attendance. Explicitly report presence as unavailable until verified kiosk punches are integrated.
- API boundary must require authenticated manager authorization and derive venue scope from the server session; do not expose this prototype publicly.
- Publishing, shift-overlap validation, staff/station foreign keys, audit provenance and cross-process concurrency tests remain pending. No real employee data.

Local standalone prototype and 3 focused unittest cases were produced in the automation workspace, but are **not** represented by this specification commit; do not claim remote implementation from this document.
