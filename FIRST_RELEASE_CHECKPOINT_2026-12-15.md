# First-release checkpoint — 2026-12-15

## Decision

**Not release-ready; remain offline/local.** This checkpoint records the remotely verifiable repository state only. It is not a security certification, successful test report, or approval to deploy.

## Source-of-truth inspection

- Repository: `kevsm92/horeca_app`.
- Target branch: `develop`.
- Inspected branch head: `d97f6d34f57b1ecb5a9b5ad34ccbcab186473a52` (2026-12-14 23:04:06 UTC), commit message: `docs: reconcile roster projection contract at release checkpoint`.
- `main` remains `46115441ddb73212178a6d24f5e5cf832485b3e7`; no change to main is made by this checkpoint.
- The latest inspected Python CI run for the develop head is run `49415435865`, completed with **failure** on 2026-12-14. The workflow's test step failed during pytest collection: **177 collection errors**. Representative failures are `ModuleNotFoundError` for top-level imports such as `break_correction_requests`, `horeca_outbox_retry_policy`, and `kitchen_allergen_gate` from tests located under `backend/`. This is a test-discovery/import-path failure; it is not evidence that 177 behavioral assertions failed.
- The workflow `.github/workflows/python-tests.yml` runs `python -m pytest --import-mode=importlib -vv --tb=long` on Python 3.12 after installing pytest. It has no dependency-install/lock step.
- The current `backend/manager_operational_metrics_wsgi.py` source includes a fail-closed ordinary-`Exception` provider boundary returning generic 503 `metrics_unavailable`; source inspection confirms the prior provider-exception gap is now addressed in code. No independent execution of its focused tests is claimed here.
- The branch includes substantial Python modules and tests, including backend workforce/roster components and operational metrics. Their presence does not establish a runnable, authenticated production HTTP application or successful end-to-end React/Python deployment.

## Verified capabilities versus release gates

| Area | Checkpoint assessment |
|---|---|
| Python domain and prototype code | Present in repository; execution not independently reproduced in this checkpoint |
| Manager metrics | Private/injected WSGI adapter and framework-neutral KPI domain are present; no public listener |
| Staff roster/workforce | Numerous backend modules and tests are present; CI collection currently blocks full suite |
| Authentication, trusted venue and explicit permission checks | Implemented in selected private adapters by source inspection; whole-application integration and independent negative-test pass are not established |
| React/Python end-to-end | Not verified at this checkpoint |
| CI/reproducibility | Workflow exists, latest develop run fails at collection (177 errors) |
| Secrets/synthetic-data audit | Not run for this checkpoint |
| Session/CSRF/origin/revocation/throttling across an integrated app | Not verified |
| Backup/restore, retention and incident response | Not verified |
| Zero-cost hosting without card or surprise billing | Not verified; no provider activated |
| Production readiness | **No** |

## Immediate blockers and next dependencies

1. Repair pytest import/package layout without broad path hacks: make backend imports package-qualified or consistently configure package roots, then prove collection and run the complete suite on Python 3.12. Keep tests isolated and avoid changing application semantics as a workaround.
2. Run focused tests for manager metrics and roster authorization/revision conflicts, then the full suite. Capture the exact CI run and test counts.
3. Reconcile the actual private WSGI adapters with a single authenticated Python application boundary: session lifecycle, CSRF/origin policy, server-derived tenant, route-level permissions, secret hygiene, and safe error handling. Do not expose a listener until independently tested.
4. Verify the React SPA consumes the versioned Python contracts with explicit loading/error/empty/unavailable/stale states; no hardcoded values may be presented as live.
5. Perform a repository secret scan and synthetic-data review; verify privacy/retention and backup/restore controls.
6. Reassess deployment only after all security gates and a truly €0, non-metered, no-card hosting route are evidenced. A static fictional-data demo is a separate option and must not imply a live backend.

## Preserved product and safety requirements

- Keep manager KPIs truthful: scheduled staff are not clocked-in staff; unavailable is not zero; sales/order value is not captured revenue.
- Keep roster writes manager-authorized, venue-scoped, revision-checked, audited and conflict-safe. Attendance remains kiosk-only; no mobile punches.
- Continue mandatory workforce, Belgian labour/GDPR safeguards, SOP/HACCP evidence provenance, opened-perishable visible-date inspection design, inventory traceability, reservations/tables, QR ordering, and payment/integration mocks as separate backlog streams.
- Use fictional records only. No real transactions, supplier orders, guest/staff data, customer communications, activated providers, paid/metered services, external accounts, or billing changes. Budget remains €0.
- Do not merge to `main` or deploy from this checkpoint.

## Scope of this checkpoint

This is a documentation-only release decision based on remote GitHub branch, file, workflow, and job-log inspection. **No local checkout, Python tests, secret scan, React build, end-to-end test, hosting verification, or deployment was performed in this run.**
