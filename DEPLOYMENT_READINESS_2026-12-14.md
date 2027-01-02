# Deployment readiness decision — 2026-12-14

## Decision

**Do not deploy.** Keep HORECA offline/local until application source, security controls, and a genuinely no-cost hosting route can be independently verified.

## Evidence inspected

- Repository: `kevsm92/horeca_app`; intended target: `develop`.
- The reachable `develop` README describes an ongoing development repository and explicitly says it is not production-ready.
- The README describes a framework-neutral `horeca_ops` KPI slice, says it has no public HTTP endpoint, and identifies authentication, RBAC, venue resolution, and live source adapters as release gates.
- Direct reads of `backend/main.py`, `app/main.py`, `pyproject.toml`, and `requirements.txt` returned 404 on `develop`. This does not prove no source exists elsewhere; it means this run could not establish a runnable application or its test/dependency setup.
- The recent-commit query exposed only the 2026-11-10 repository initialization commit. That commit says historical sprint archives are not included.

## Release gates not demonstrated

1. Reproducible checkout, dependency lock, build and test commands.
2. Authenticated HTTP boundary, server-derived venue context, route authorization and tenant-isolation negative tests.
3. Session-cookie, CSRF, origin validation, revocation and throttling controls.
4. Secret scanning and evidence that no credentials or production personal data are present.
5. Backup/restore, logging, retention and incident-response controls.
6. A hosting offer proven €0 and non-metered, with no card requirement and no credible surprise-billing path.

No hosting provider was activated or represented as verified. No external account, credential, payment provider, customer/staff data, or production endpoint was created.

## Safe next steps

- Recover and inspect the actual latest Python source and tests on `develop`; identify the KPI/roster implementation and exact revision.
- Run documented tests and secret/synthetic-data checks from a reproducible checkout.
- Close authentication, RBAC, venue isolation, CSRF/session and authorization gates before considering backend exposure.
- If later authorized, assess a strictly static fictional-data demo separately from backend deployment.
- Keep `main` unchanged until a reviewed release PR is warranted.

## Scope and limitations

This is a deployment-readiness decision record, not a security certification, hosting-price verification, test report, or claim that a static demo exists. The €0 constraint remains binding.