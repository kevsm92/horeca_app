# HORECA

HORECA restaurant operations application — development repository.

## Branch workflow

- `main`: reviewed integration baseline.
- `develop`: ongoing implementation work from hourly development sprints.

The repository was initialized on 10 November 2026. Historical sprint ZIP archives are **not** included in this initial commit; earlier sprint results must be recovered and independently verified before being integrated. Do not interpret this repository initialization as a production-ready application.

Security, privacy and cost policy: use synthetic test data, keep spending at €0, and do not enable real payment processing, unsafe deployments or customer/staff data collection without the required safeguards.

## Manager operational statistics

The horeca_ops operational KPI slice distinguishes explicit zero from unavailable source data and counts actual clock-in records separately from scheduled staff. It is framework-neutral and does not expose a public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain release-gated follow-up work.
