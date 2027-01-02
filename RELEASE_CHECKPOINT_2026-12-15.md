# HORECA first-release checkpoint — 2026-12-15

Evidence-bounded status note. `develop/README.md` describes a framework-neutral `horeca_ops` operational KPI slice that distinguishes explicit zero from unavailable data and actual clock-ins from scheduled staff. It also explicitly says the KPI slice has no public HTTP endpoint and that authentication, RBAC, venue resolution and live source adapters remain release-gated. `main/README.md` does not contain this KPI status paragraph.

## Verification limits

The GitHub file reader returned README.md from both branches. Attempts to read likely backend paths (`backend/README.md`, `backend/app.py`, `backend/main.py`, `backend/requirements.txt`, `backend/tests/test_roster.py`, `docs/DEVELOPMENT_LOG.md`) returned 404. The connected tools did not provide a usable repository tree or executable checkout. Therefore Python source, React integration, tests, migrations, roster writes, operational aggregates and release builds were not verified or run. This note does not approve release or deployment.

## Release gates — not verified

- Python HTTP API and menu endpoint.
- Authentication, session/CSRF controls and revocation.
- Server-derived venue isolation and RBAC (README explicitly calls these release-gated).
- Roster create/edit/publish revision checks, conflict handling and audit trail.
- KPI source provenance, timestamps, stale/unavailable semantics beyond README-level description.
- React-to-Python end-to-end integration.
- Automated tests, reproducible build, secret scan and synthetic-data scan.

## Next priorities

1. Restore repository tree access and inspect the actual `develop` head and Python source/tests before coding.
2. Run focused existing Python tests; establish real roster/KPI implementation and missing cases.
3. Continue issue #4 with the next missing Python-only, venue-scoped, manager-authorized roster/KPI increment, including optimistic revision/conflict checks and audit provenance.
4. Keep scheduled shifts distinct from actual kiosk clock-ins; no mobile punches, attendance inference or employee scoring.
5. Verify menu/API dependency and React contract separately; do not introduce a Node server.
6. Keep API security gates and regression tests mandatory before exposure.

## Restrictions observed

No accounts, credentials, paid services, trials, payment providers, transactions, supplier orders, communications, production data, billing changes or deployment were created or activated. Main was not modified. No unrelated repository was accessed. All future fixtures remain synthetic and spend remains €0.

Checkpoint date: 2026-12-15.
