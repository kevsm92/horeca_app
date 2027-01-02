# 2026-12-31 — Manager recurring-availability planning projection

## Delivered increment

Adds a pure Python manager projection over employee-declared recurring weekly availability preferences. It expands effective preferences into the selected Monday-based week, using the venue IANA timezone and each preference's effective start/end dates.

This is a roster-planning input only. It does not create, publish, amend, or guarantee shifts; infer attendance; calculate statutory hours; or make employment decisions.

## Access and privacy boundary

- Requires an authenticated manager/owner/HR-manager principal, trusted venue identity, and the existing `staff.availability.review` capability.
- Venue scope is derived from the principal. Foreign-venue rows are excluded before their contents are examined.
- Returns only the employee identifier and the local preference interval/date needed for planning. Free-text labels and other employee fields are omitted.
- Bounded to 500 expanded rows. Duplicate preference identifiers and malformed same-venue records fail closed.
- No HTTP route or storage adapter is introduced; route/session/CSRF/RBAC gates remain separate.

## Semantics

A preference is not a shift, clock-in, actual presence, contractual guarantee, or proof of availability on the day. Managers must compare it with approved leave, qualification/station eligibility, existing roster constraints and human review before publishing a roster. The projection is not a Belgian working-time or collective-agreement compliance calculation.

## Focused tests

`backend/test_manager_recurring_availability.py` covers manager authentication/role/capability, venue isolation, effective dates, weekday expansion, revoked preferences, timezone consistency, invalid intervals, duplicate IDs, bounded results and non-attendance semantics.

No local checkout or executable Python environment was available during this GitHub-only run. The focused test file is committed for CI execution; no passing test result is claimed until the resulting workflow run is inspected.

## Constraints

Synthetic identifiers only. No real employee data, mobile punch capability, external service, paid dependency, customer communication, production API exposure or deployment.
