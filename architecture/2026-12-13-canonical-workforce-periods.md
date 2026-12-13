# Canonical workforce analytics period gate — 2026-12-13

## Increment
Added an offline Python policy primitive that accepts only Monday-aligned ISO weeks or first-of-month calendar months. It emits stable period identifiers and half-open date bounds. Arbitrary daily/custom ranges are rejected so a future manager analytics endpoint cannot accidentally offer an unrestricted range-filter surface.

## Security and privacy boundary
- This is not authentication, venue isolation, a query ledger, differential privacy, anonymisation, or a complete defence against differencing.
- Callers must enforce authenticated manager/owner access and server-derived venue scope.
- Apply the same canonical period identifier to dashboard and export paths.
- Complementary suppression and query-history/budget controls remain required before exposing workforce trends over an authenticated API.
- Operational roster and live staffing workflows are not subject to this trend-period restriction.

## Focused tests
The companion test module covers stable weekly bounds, December-to-January month rollover, rejection of noncanonical starts/granularities, and invalid input types. Tests are committed for CI execution; no local checkout/runtime was available in this run, so no local pass is claimed.

## Status
Offline synthetic-data policy helper only. No HTTP route, persistence, staff-level payload, live data, or deployment is introduced.
