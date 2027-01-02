# Break-adjusted station target assessment — 2026-12-30

## Increment

Add a separate planning projection that compares venue-configured station staffing targets with available staff, rather than treating everyone with an open kiosk punch as immediately deployable. It consumes the existing StationAvailability projection and leaves the older scheduled/present target assessment unchanged.

## Semantics

- Scheduled, clocked-in, on-break, and available counts remain distinct.
- A known availability shortfall is below_target; a known target met is at_or_above_target.
- Incomplete break history with clocked-in staff yields unknown and a null availability gap. It is never coerced to zero or rendered as a healthy staffing result.
- If no staff are clocked in, availability is a known zero even when the break event source is unavailable; there is no active person whose break state needs reconciliation.
- availability=None means the projection source itself is unavailable; an empty sequence means a verified empty observation.
- Targets are manager-configured operational planning inputs, not legal or statutory staffing minima.
- Output is station-level only; it exposes no employee identity, individual break timestamp, absence reason, or health data.

## Validation

Ten focused tests cover break-adjusted shortfall, unknown propagation, zero-clocked-in behavior with missing break source, verified empty observations, unavailable source, absent targets, duplicate stations, count reconciliation, invalid targets, and completeness consistency. A dedicated path-filtered GitHub Actions workflow runs only this focused test file, because the repository-wide Python workflow currently fails during collection in unrelated legacy/prototype test modules (67 collection errors on the inspected head). The focused workflow result must be checked after push; this change does not claim that the broader suite is repaired.

## Safety and cost

Synthetic station identifiers only. No public API, real staff records, mobile punches, employee scoring, automatic discipline, external integrations, deployment, or paid dependency.
