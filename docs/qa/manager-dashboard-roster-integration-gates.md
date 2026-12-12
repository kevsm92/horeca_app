# Manager dashboard + weekly roster: focused integration QA gates

Date: 2026-12-06
Target: `develop`
Status: test plan only; no executable backend source was available for verification in this run.

## Verified baseline

- Issue #4 defines the manager dashboard and weekly roster acceptance slices.
- The frontend roster commit `05db6f6bb4d228eb064693e6c94a785779acd87e` is a fictional, browser-only schedule grid. It explicitly does not implement attendance, authorization, or persistence.
- The approved HORECA Time architecture keeps scheduled shifts in the main HORECA domain and actual attendance in a separate kiosk-only Time domain. The manager projection must distinguish the two and expose freshness.
- No verified Python HTTP application, manager statistics implementation, or runnable repository test suite was available from the source paths inspected here. This document does not claim those components are absent from every branch.

## One end-to-end synthetic scenario

Use two fictional venues (A and B), a manager authorized only for A, and synthetic workers/shifts in both venues.

1. Publish a roster snapshot for venue A with a monotonically increasing revision and a server-generated publication timestamp.
2. Create one scheduled shift that has no attendance event. The manager view must show `SCHEDULED`, not present/clocked-in.
3. Append a valid kiosk attendance event for a different scheduled worker. The manager projection may show actual presence only after consuming that event; preserve its server timestamp and source freshness.
4. Append a clock-out event and verify the projection removes current presence without rewriting the roster snapshot.
5. Request venue B data using the venue A manager session. The API must deny the request or return an intentionally indistinguishable not-found response; it must never return B identifiers or aggregates.
6. Submit a roster edit against the current revision, then submit a second edit using the now-stale revision. The second mutation must fail with a conflict and leave the published snapshot unchanged.
7. Query an operational KPI whose source domain is not implemented. Return an explicit unavailable state and reason; never substitute zero or fictional live values.

## Required invariants and focused tests

| Area | Assertion |
|---|---|
| Identity and authorization | Unauthenticated requests are rejected; only the manager capability can read manager projections or mutate rosters. |
| Tenant isolation | Every read and write is scoped by server-derived venue membership; caller-supplied venue IDs cannot widen scope. |
| Schedule vs attendance | A scheduled shift alone never implies actual presence. Attendance is sourced only from the kiosk Time projection. |
| Projection freshness | Include source event time and projection refresh time; stale or missing projections are visibly unavailable, not labelled live. |
| Roster concurrency | Mutations require expected revision; stale revisions conflict; failed writes are atomic. |
| Time integrity | Attendance events remain append-only; duplicate event/idempotency keys do not create duplicate presence. |
| KPI provenance | Orders, kitchen, tables, reservations and sales are shown only when a verified source exists. Order value is not captured revenue. |
| Privacy | Use synthetic identities; expose only fields required for staffing operations; no diagnosis, employee scoring or mobile punch endpoint. |
| Failure handling | Time source outage, database error and malformed projection fail closed with explicit unavailable status. |

## API response contract guidance

Keep the manager projection read-only and versioned. A response should carry `schema_version`, `venue_timezone`, `as_of`, `source_updated_at`, `freshness`, and distinct collections for `scheduled_shifts` and `actual_attendance`. Each KPI should carry a status (`available`, `unavailable`, `stale`, or `forbidden`), source identifier, observation time and value only when available. Do not expose raw Time credentials or permit the main app to write attendance.

Roster mutations should use a server-enforced expected revision and return the new revision. Publish and edit operations need manager authorization, an audit event and an idempotency key. No external notifications are part of this prototype.

## Execution status and blockers

- Executed automated tests: none; repository runtime and dependency manifests were not available to run.
- Backend contract tests, authorization tests, venue-isolation tests and concurrency tests remain release gates.
- The frontend commit above has its own four Node unit tests in its patch, but they were not rerun in this session and do not test Python/API integration.
- Do not deploy or expose an API until authentication, CSRF, venue authorization, secret hygiene and relevant tests are verified.

## Next implementation dependency

Recover/inspect the current `develop` Python source and test configuration, then implement the smallest read-only authenticated manager projection over verified roster and kiosk attendance data. Add the scenario above as executable Python integration tests before connecting the React manager dashboard.