# Staff availability read contract (design increment)

Status: proposed domain/API contract; not an HTTP endpoint and not a claim of implemented authorization.
Date: 2026-12-21

## Scope

Define a read-only query for an employee's recurring weekly availability preferences. This is deliberately separate from shift publication and from the lifecycle mutation that withdraws an active preference (tracked in PR #12). Availability is a preference signal, not a shift, attendance record, contractual guarantee, or proof that a person can work.

## Query boundary

A future authenticated application service may expose a versioned read such as `GET /api/v1/staff/me/availability`. The route must derive the venue and employee from the authenticated server-side principal and active membership; it must not accept either identifier as an authority-bearing query parameter.

A manager-facing read must use a separate permission (for example `staff.availability.read`) and must be restricted to the principal's active venue. A staff self-read must be limited to the authenticated employee. No cross-venue lookup or arbitrary employee enumeration.

## Response semantics

Return only the minimum fields needed to interpret the preference:

- stable preference identifier;
- weekday and local start/end time, including explicit support for an interval crossing midnight;
- applicable IANA venue timezone (or a validated employee preference timezone where policy explicitly allows it);
- effective-from and optional effective-until dates;
- lifecycle state (`active` or `withdrawn`);
- positive integer revision;
- recorded-at timestamp in UTC and actor provenance suitable for audit.

Do not return contact details, absence reasons, health information, payroll data, or free-text notes in this read model. Do not silently coerce invalid or missing timezone data.

## Consistency and interpretation

- Sort deterministically by weekday, local start, then stable identifier.
- Preserve the stored revision and UTC provenance; do not manufacture a new revision on read.
- A withdrawn preference remains visible in an authorized historical view but is excluded from the current effective-preference view.
- Empty means no effective preferences exist. Unavailable/error is not empty.
- A read must never create, publish, or alter a roster shift.
- A manager must still resolve staffing needs against applicable rules, rest periods, qualifications, shift conflicts and employee confirmation; availability is not an automatic scheduling decision.

## Required focused tests before endpoint exposure

1. Staff principal can read only their own active-venue preferences.
2. Manager with the explicit read permission can read only the resolved venue.
3. Missing authentication, inactive membership, missing permission and cross-venue attempts fail closed.
4. Client-supplied venue/employee identifiers cannot override principal-derived scope.
5. Withdrawn records are excluded from the effective view but retained in an authorized history view.
6. Empty, unavailable and forbidden outcomes remain distinct.
7. Cross-midnight intervals, timezone validation, stable ordering and revision preservation are covered.
8. Read path is side-effect free (no revision increment, event append, or shift mutation).

## Dependencies / non-goals

This contract depends on the recurring-availability record and withdrawal lifecycle being accepted and integrated. PR #12 is still open; this document does not assume its code is on `develop`. Persistence, transactional audit, HTTP authentication, CSRF, venue authorization and API integration remain separate gates. No mobile punch functionality, notifications, payroll, real staff records, external service, or deployment is introduced.

This is an internal engineering design artifact, not legal advice or a statement of Belgian employment-law compliance.
