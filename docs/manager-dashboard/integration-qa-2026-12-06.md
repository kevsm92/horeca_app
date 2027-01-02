# Manager dashboard integration QA slice — 2026-12-06

Status: test plan only; no application code or executable test suite was available in the verified branch snapshot inspected for this increment.

## Scope

Define a narrow acceptance matrix for the manager operational-statistics dashboard's source-state semantics. This is not a release-wide QA plan and does not assert that a live API, authenticated route, or frontend integration exists.

## Contract invariants

- A numeric zero is a measured value; unavailable, forbidden, stale, loading, mock, and empty are distinct states.
- Scheduled shifts never imply attendance. "Working now" counts only verified clock-in events within the applicable venue and time window.
- Order value is not captured revenue. Sales/revenue metrics remain unavailable unless a verified source establishes capture/settlement semantics.
- Every displayed aggregate carries a source identifier and an as-of timestamp with an explicit timezone. Missing timestamps are not silently replaced with browser time.
- Venue scope and manager authorization are resolved server-side before any aggregate is returned. Client-supplied venue identifiers are not authority.
- No mobile punches, real staff records, customer data, payment activation, or external notifications are in scope.

## Focused acceptance matrix

| Fixture / condition | Expected result |
|---|---|
| Verified source returns count 0 | Display numeric zero with source and as-of timestamp |
| No source adapter configured | Display unavailable, not zero |
| Source returns no rows for requested interval | Display empty; preserve distinction from unavailable |
| Source denies manager permission | Display forbidden; do not leak aggregate values |
| Source timestamp exceeds configured freshness policy | Display stale with timestamp; do not label live |
| Source reports mock fixture | Display mock/demo provenance; never label live |
| Scheduled shift without clock-in | Count as scheduled only; not present |
| Clock-in event belongs to another venue | Exclude it from this venue's aggregate |
| Order total exists but capture state is absent | Do not report captured revenue |
| Two refreshes complete out of order | Older response must not overwrite newer requested state |
| Time interval crosses midnight | Aggregate by explicit venue timezone and documented interval boundaries |

## Minimum test evidence required before integration

1. Unit tests for each state mapping above.
2. Authorization negative test and cross-venue isolation test at the Python service boundary.
3. Deterministic timezone-boundary test, including a daylight-saving transition fixture.
4. Contract test asserting source/as-of metadata and metric semantics.
5. Frontend stale-response test if/when a React consumer is present.
6. CI result tied to the exact commit; no deployment based on this document alone.

## Release blockers / dependencies

- Verify the actual Python operational domain module and its tests from the current `develop` tree; the inspected `README.md` describes a framework-neutral KPI slice but does not identify source paths.
- Verify authenticated HTTP routing, server-derived venue context, manager RBAC, and session/CSRF protections before exposing any endpoint.
- Verify the React consumer and its loading/error/forbidden/stale/empty states before claiming end-to-end integration.
- Obtain real operational data only after separate privacy and security approval. Until then, use fictional fixtures exclusively.

## Execution record

- Inspected `develop/README.md`; it documents the framework-neutral `horeca_ops` KPI slice and explicitly says no public HTTP endpoint is exposed.
- Candidate backend paths `backend/app.py`, `backend/roster.py`, `backend/tests/test_roster.py`, and `pyproject.toml` were not found on `develop`.
- GitHub code search did not return roster/KPI source files. Therefore no executable application tests were run in this increment.
- This document is a focused integration-readiness artifact, not proof of implementation, security, or test completion.
