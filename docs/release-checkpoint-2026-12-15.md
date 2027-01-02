# HORECA first-release checkpoint — 2026-12-15

Status: **not release-ready; local/offline development only**. This is an evidence-based checkpoint, not a certification or deployment approval.

## Scope of this checkpoint

Record the verified repository state and explicit release gates after the manager dashboard / weekly roster workstream. No production data, live integrations, payment activation, public service, or external communication is involved.

## Verified source inspected on `develop`

- `README.md` describes `main` as the reviewed integration baseline and `develop` as the hourly implementation branch. It explicitly says the repository initialization is not production-ready and that the operational KPI slice is framework-neutral, with no public HTTP endpoint.
- `horeca_ops/operational_stats.py` defines typed operational metrics and aggregates for clocked-in staff, scheduled staff, upcoming shifts, requests, orders, kitchen tickets, occupied tables and captured sales in integer cents. It distinguishes unavailable values from zero, carries source/as-of timestamps and can mark stale values. It is a domain function, not an authenticated API.
- `horeca_ops/attendance.py` projects venue-scoped append-only clock/break events into working/on-break/clocked-out state. It rejects cross-venue events, duplicate IDs, naive timestamps, non-chronological events and invalid transitions. The module docstring explicitly delegates venue resolution and authorization to its caller; it does not provide that boundary.
- `tests/test_operational_stats.py` contains focused cases for unavailable-vs-zero, venue identifier validation, integer-cent validation, timezone awareness, stale/future timestamps and freshness thresholds. The test file was inspected, but tests were **not executed in this checkpoint**.
- Commit `05db6f6bb4d228eb064693e6c94a785779acd87e` adds a fictional weekly roster React component and navigation/tests. The roster is explicitly planned-only; create/publish controls are disabled and the UI says an authorized Python roster API is required. Its diff was inspected; its test suite was **not executed in this checkpoint**.

## Release gate assessment

| Gate | Evidence / status | Required before release |
|---|---|---|
| Python HTTP application | Not verified; README says KPI slice has no public HTTP endpoint | Identify/implement one supported Python HTTP app and lifecycle |
| Authentication and session security | No authenticated route verified in inspected files | Session lifecycle, secure cookies, revocation, throttling and CSRF/origin defenses |
| Authorization / venue isolation | Domain functions accept venue IDs but do not authenticate callers or derive venue scope | Server-derived venue context, role checks and cross-tenant negative tests |
| Weekly roster persistence and revision control | UI is fictional fixture-only; no roster API verified | Persistent venue-scoped roster, manager authorization, optimistic revision checks, overlap validation and audit |
| Actual attendance | Pure projection exists; no trusted event-ingestion boundary verified | Authorized kiosk-only event ingestion, server timestamps, idempotency and correction workflow |
| KPI source integrity | Aggregator exists; live source adapters not verified | Bind each metric only to verified authoritative source; keep unavailable distinct from zero |
| Menu API / React integration | Not verified in this checkpoint | Authenticated venue-scoped Python menu endpoint and React read contract |
| Payments / external integrations | No live provider activation permitted | Keep adapters simulated; no real transactions or outbound actions |
| Secrets / synthetic data | No secret scan or full repository scan run here | Run repository-wide secret scan and synthetic-data review in CI |
| Regression / reproducibility | Tests inspected but not run; no build/test workflow result verified | Execute backend and frontend suites, build, contract, accessibility and security tests from a clean checkout |
| Hosting / deployment | No hosting plan verified against no-card, non-metered, no-surprise-billing criteria | Remain offline/local unless every cost and security gate is independently verified |

## Decision

Do **not** deploy, publish a public backend, connect real venue data, enable payment providers, or treat dashboard fixtures as live. The current evidence supports continued local development only. A static fictional-data demonstration may be considered separately, but is not authorized by this checkpoint.

## Prioritized next dependencies

1. Continue workforce foundations: secure staff identity/role model and manager-authorized, venue-scoped roster persistence; preserve kiosk-only attendance.
2. Implement the minimal authenticated Python HTTP boundary only after the actual framework and session model are inspected; derive venue scope on the server and add denial tests before exposing data.
3. Connect verified roster and KPI reads to the frontend only after the API contract and authorization tests exist.
4. Resume the menu catalog Python-to-React integration as an explicit dependency; do not substitute fixture data for a real endpoint.
5. Execute focused tests for every new increment; schedule the broader validation campaign for 2027-01-22 through 2027-03-21 as directed.

## Evidence limitations

This checkpoint inspected selected files and a referenced frontend commit through GitHub. It did not obtain a complete repository tree, inspect every route/model, execute CI or local tests, scan all files for secrets, or verify branch protection/hosting settings. Absence of evidence here is not proof that a component does not exist elsewhere in the repository.