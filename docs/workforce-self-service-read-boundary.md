# Workforce read-model trust boundary (2026-12-20)

## Scope of this increment

Define the contract boundary for the next staff-facing self-service read slice. This document does not add an HTTP route, authenticate a person, or claim that a portal is available.

## Required identity context

A future request must resolve an authenticated principal from a server-verified session. The client must not submit an authoritative `venue_id`, `staff_id`, role, or permission. Resolve the venue membership and staff-record association from trusted server-side records for that principal.

## Read authorization

- A staff self-service principal may read only their own explicitly permitted profile, published shifts, and their own recorded time/break events.
- A manager read is a separate permission and must be scoped to the manager's active venue membership.
- HR-restricted absence details, contract/rate data, payroll exports, and other employees' private records are not included in the ordinary staff self-service projection.
- Unknown, disabled, revoked, or ambiguous memberships fail closed. Do not fall back to a default venue.

## Projection rules

- Scheduled shifts and actual punch events remain distinct facts. A scheduled shift never implies attendance.
- Preserve event timestamps with timezone offsets; render in the venue timezone without discarding the original instant.
- Corrections are additional attributable records with approval provenance, not silent mutation of the original event.
- Absence data in general workforce views is limited to the minimum operational status/date information; no diagnosis or inferred health data.
- Missing source data is represented as unavailable, not as zero or as an empty successful result.

## Minimum negative tests before enabling a route

1. Unauthenticated request is rejected.
2. Staff member A cannot read staff member B's record, including by changing a path/query identifier.
3. Venue A manager cannot read venue B records, even when both venues share a staff display name.
4. Client-supplied venue/role fields cannot widen access.
5. Revoked membership and disabled staff identity fail closed.
6. HR-only fields are absent from ordinary staff and manager projections.
7. Timestamp offsets and original event provenance survive serialization.

## Delivery gate

No public endpoint or real employee data until session authentication, CSRF/origin protections for state-changing requests, server-derived tenant isolation, RBAC, secret hygiene, and focused negative tests are verified. No mobile punch flow is introduced; attendance capture remains kiosk-only per product direction.

## Status

Architecture contract only. The current repository evidence inspected for this increment confirms a framework-neutral operational KPI aggregator and its focused unit tests; it does not establish a verified authenticated Python HTTP application or a staff self-service endpoint. No deployment, external integration, employee communications, or paid service is involved.
