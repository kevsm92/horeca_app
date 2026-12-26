# HORECA first-release checkpoint — 2026-12-15

## Verification boundary

This checkpoint records only facts verified through the repository's accessible GitHub contents and issue metadata on 2026-12-15. It is not a release approval.

- Repository: `kevsm92/horeca_app`
- Working branch: `develop`
- Stable integration branch: `main` (not modified by this checkpoint)
- The accessible `develop/README.md` describes HORECA as a development repository and explicitly says the operational KPI slice is framework-neutral, has no public HTTP endpoint, and still requires authentication, RBAC, venue resolution, and live source adapters.
- The accessible README does not provide executable source, dependency manifests, test commands, or CI results. Attempts to retrieve likely entry points (`backend/main.py`, `app/main.py`, `pyproject.toml`, `requirements.txt`) returned 404. Therefore no source-level test or security claim can be made from this inspection.
- Issue #4 remains open and defines the manager operational dashboard and weekly roster acceptance slices. Issue #5 remains open and makes sales widgets dependent on a verified completed-sales source.

## Release gate status

| Gate | Verified status |
|---|---|
| Python HTTP API and authenticated session | Not verified; README explicitly says no public HTTP endpoint |
| Server-derived venue isolation and RBAC | Not verified; listed as follow-up |
| CSRF/session protections and secret hygiene | Not verified |
| Roster writes with revision/conflict checks | Not verified from accessible source |
| Trusted live operational data sources | Not verified; source adapters remain follow-up |
| Sales/revenue semantics | Not verified; do not equate order value with captured revenue |
| Automated test suite and CI | Not verifiable from accessible source |
| Static demo / hosting safety | Not assessed; no deployment attempted |

## Safe operating decision

Keep the application offline/local. Do not expose a FastAPI/Python backend or publish a dashboard as live. No hosting provider, account, credential, payment processor, external service, or paid/metered resource was activated. All future examples must remain synthetic.

## Next dependencies

1. Recover and inspect the complete current `develop` tree and test workflow, including the actual `horeca_ops` package and roster implementation.
2. Run the repository's documented test suite in a reproducible environment and add focused tests for every new feature.
3. Verify the authentication/session boundary, server-derived venue context, manager authorization, CSRF defenses, and secret handling before any HTTP exposure.
4. Verify roster persistence, revision checks, overlap/conflict rules, and audit provenance against the real implementation.
5. Connect operational KPIs only to authoritative, timestamped sources; report unavailable data as unavailable, never as zero or fabricated live values.
6. Continue workforce foundations on 2026-12-16 as scheduled, preserving kiosk-only attendance and employee privacy.

## Scope of this checkpoint

Documentation only. No application source, schema, production data, unrelated repository, deployment, or `main` branch was changed. No automated tests were run because the executable source and test configuration were not retrievable in this inspection.
