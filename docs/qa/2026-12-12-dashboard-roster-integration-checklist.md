# Dashboard and weekly roster integration gates

Date: 2026-12-12  
Scope: one focused integration-QA increment for issue #4.  
Status: **verification plan only**; this document does not assert that the checks have run or passed.

## Verified baseline and boundary

The current `develop` README describes a framework-neutral `horeca_ops` operational KPI slice. It explicitly says the slice has no public HTTP endpoint and that authentication, RBAC, venue resolution and live source adapters remain release-gated. The recorded weekly-roster UI increment (commit `05db6f6bb4d228eb064693e6c94a785779acd87e`) is explicitly fictional and planned-shifts-only; its create/publish controls are disabled. Do not treat either surface as a live integrated system.

This checklist is for the existing Python backend and React SPA. It does not introduce a Node server, live data, mobile punches, external notifications or deployment.

## Contract cases required before enabling live reads

| Case | Fixture / action | Required observable result |
|---|---|---|
| Authorized manager | Authenticated manager, server-resolved venue A | Only venue A data returned; response identifies source freshness and venue-local time basis. |
| Unauthenticated | No valid session | Denied; no KPI or roster payload. |
| Insufficient role | Authenticated non-manager | Forbidden; no partial roster or staff attendance leakage. |
| Cross-venue attempt | Venue A manager attempts to select venue B via query/body | Venue B selector is ignored or rejected; no venue B data. |
| Scheduled vs present | Scheduled shift without punch; separate valid kiosk punch | First remains scheduled-only; second may count as actually present. Schedule alone never increments present count. |
| Missing source | KPI source adapter absent/fails | Explicit unavailable state and reason; never silently converted to numeric zero. |
| Genuine zero | Verified source returns zero for the interval | Explicit numeric zero, distinct from unavailable and empty. |
| Stale source | Source timestamp exceeds documented freshness policy | Stale state with source timestamp; do not label as live/current. |
| Empty roster | Authorized week has no shifts | Empty state; not a failed request and not a set of inferred days off. |
| Week boundary | Mon–Sun range spanning month/year and a cross-midnight shift | Stable venue-timezone boundaries; shift end date is represented unambiguously. |
| Concurrent roster edit | Two managers submit same expected revision | At most one write succeeds; the other receives a conflict and must reload. |
| Audit provenance | Authorized roster edit/publish | Actor, venue, action, revision and server timestamp recorded; no external notification sent. |

## React integration assertions

- Loading, forbidden, error, empty, stale and unavailable are separate states.
- Abort or ignore superseded week requests; a late response cannot overwrite the currently selected week.
- Cancel in-flight reads when the view is abandoned; avoid polling while hidden.
- KPI values show source timestamp and data status. Order value is not described as captured revenue.
- The roster labels planned shifts separately from attendance. Unknown data is not rendered as “Off”.
- Keep the existing fictional demo clearly marked as demo-only until an authenticated API contract is available.
- Accessible text/table equivalents accompany visual charts; status is not communicated by colour alone.

## Execution record

No repository test runner, dependency manifest, Python API implementation or authenticated HTTP route was fetched and executed in this run. Therefore **no tests are claimed as passing**. Before treating this gate as complete, inspect the actual backend and frontend test commands, run the focused Python and React contract suites, and record command output plus the tested commit SHA.

## Release blockers

1. No verified public/authenticated HTTP endpoint is established by the README baseline.
2. Authentication, manager RBAC and server-derived venue resolution remain explicit release gates.
3. Actual clock-in source and operational KPI adapters must be verified before reporting live presence or sales.
4. No live roster create/edit/publish should be enabled until server-side validation, revision conflict handling and audit provenance are implemented and tested.

All fixtures must be synthetic. No public backend, real staff data, real transactions, paid services or deployment are authorized by this checklist.
