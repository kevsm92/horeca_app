# 2026-12-25 — Manager KPI freshness downgrade

## Scope

A bounded operational-statistics increment for issue #4: metric observations now become stale when their timestamp exceeds a caller-supplied freshness window. The default policy is 300 seconds; integrations can set a different nonnegative integer appropriate to their source and refresh cadence.

## Contract

- A valid zero remains an available zero while fresh; it is never used to represent missing data.
- An unavailable metric remains unavailable with a null value and no observation timestamp.
- A fresh upstream stale state remains stale.
- An otherwise available observation older than the freshness window is downgraded to stale, retaining its original value and normalized UTC timestamp for transparent display/audit.
- The boundary is inclusive: an observation exactly max_age_seconds old remains available.
- Invalid policy values (negative, boolean, float, string), naive/future timestamps, invalid counters and cross-venue context are rejected.
- This is a pure Python contract helper; it does not fetch data, authorize a manager, establish venue identity, or make an HTTP endpoint. The caller must pass a trusted expected venue and source timestamp.

## Verification

Focused command: python -m unittest -v test_operational_metric_contract.py — 9 tests passed in the isolated local check.

## Limits

No frontend changes, API wiring, real venue/staff data, live integrations, deployment or spending. UI consumers must render stale distinctly from available, unavailable, loading, forbidden and empty.
