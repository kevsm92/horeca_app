# 2026-12-31 — Manager roster availability composition contract

## Scope

Define the next manager-planning projection that composes the existing recurring weekly availability preferences with approved one-off dated availability exceptions. This is a planning aid only: it must not create, cancel, move, publish, or mark attendance for any shift.

## Verified baseline at develop head

- `backend/manager_recurring_availability.py` projects active same-venue recurring preferences for a Monday-based week, with deterministic ordering and bounded offset pagination.
- `horeca_ops/dated_availability.py` defines immutable venue-local dated exceptions (`AVAILABLE` / `UNAVAILABLE`) and constrained manager decision provenance.
- `tests/test_dated_availability.py` covers the dated-exception value-object invariants.
- The latest develop commit is `f81e5e3b49fc5f8b2f4e936bb4acbf40e4ad96cd`; this document is a new integration contract, not a claim that the composition exists.

## Projection contract

Input must be assembled by a trusted service from one venue and one roster revision. The caller supplies an authenticated manager principal with the venue-scoped availability-review capability, the Monday week start, the venue IANA timezone, the recurring preference rows, the dated exception rows, and the same immutable roster revision identifier used for the manager's planning view.

1. Derive venue and authorization from the trusted principal. Reject missing identity, unauthenticated callers, non-manager roles, and missing capability. Never accept venue or staff scope from query/body fields.
2. Exclude foreign-venue rows before parsing their contents. Reject duplicate stable IDs within the selected venue rather than silently choosing one.
3. Include only active recurring preferences. Include dated exceptions only when status is `APPROVED`; pending, rejected, and withdrawn requests are informational workflow records and must not affect availability.
4. Evaluate exception dates as inclusive venue-local calendar dates. Whole-day exceptions apply to the full local day. Partial-day intervals use the venue-local wall-clock range and must be resolved through the established DST resolver before comparing with shift instants. Reject ambiguous/nonexistent local times until an explicit resolution is recorded; never guess an offset.
5. For each employee/date, retain the recurring preference as the baseline and return approved exceptions as explicit overlays. Do not destructively rewrite the recurring preference. If multiple approved exceptions overlap, return a conflict requiring manager review; do not choose a winner based on input order.
6. A dated `UNAVAILABLE` overlay marks a planning conflict for intersecting scheduled shifts. A dated `AVAILABLE` overlay expresses employee availability only; it is not a request for, guarantee of, or automatic creation of a shift.
7. Do not infer actual attendance from a schedule, preference, exception, kiosk punch, or absence record. Attendance remains a separate event-backed state.
8. Sort deterministically by date, local start, employee ID, and source ID. Bound each source collection and the combined result. Pagination must preserve a single roster/data revision across pages; offset pagination over independently changing in-memory collections is not a snapshot guarantee.
9. Return minimal fields only: opaque employee/source/shift IDs, date and interval, source kind, approved status, conflict code, venue timezone, roster revision, and a stable continuation token. Exclude absence category, diagnosis, free text, personal notes, payroll, and unrelated staff profile fields.

## Conflict semantics

Use explicit machine-readable states:
- `no_declared_conflict`: no applicable approved exception or recurring unavailability intersects the shift;
- `unavailable_overlap`: an approved unavailability intersects the shift;
- `availability_window_mismatch`: a shift falls outside the employee's declared available window, when a preference is being used as a planning signal;
- `overlapping_approved_exceptions`: approved dated overlays conflict and require review;
- `time_resolution_required`: local interval cannot be resolved unambiguously;
- `source_revision_mismatch`: inputs do not share the expected planning revision.

These states are advisory planning facts, not employee fault, legal findings, or disciplinary signals. A manager must explicitly resolve a conflict before publishing a roster. Preserve the employee's request and the manager's resolution as separate auditable events.

## Focused acceptance tests for the implementation increment

- Manager authentication, role, capability and principal-derived venue are mandatory.
- Cross-venue rows cannot leak identifiers or cause validation errors in the selected venue.
- Pending/rejected/withdrawn exceptions do not affect the planning result; approved exceptions do.
- Whole-day and partial-day overlays handle month/year boundaries and inclusive end dates.
- Brussels DST gap/fold values require explicit resolution.
- Overlapping approved exceptions produce a conflict independent of input order.
- Available exceptions never synthesize shifts; unavailable exceptions never silently delete or move shifts.
- A recurring preference remains unchanged after projection.
- Shift/attendance state is not inferred or mutated.
- Stale roster revision and mismatched source snapshots fail closed.
- Stable ordering, bounded pagination and continuation across a fixed revision are deterministic.
- Response omits free text, absence details, health data and payroll fields.

## Dependencies and non-goals

Implementation depends on a trusted storage adapter that can read recurring preferences, dated exceptions and roster shifts under one venue/revision boundary, plus the existing DST resolver and manager capability service. This contract does not add an HTTP route, persistence migration, notifications, mobile punches, payroll, or any production-data access. Synthetic fixtures only; no external communications, deployment, paid services, or live integrations.

## Verification status

Architecture contract only. No executable code or automated tests changed or ran in this increment. The GitHub connector can inspect and write repository content but does not provide a checked-out Python environment here, so no test pass is claimed. Before implementation, obtain a local/CI checkout and run the focused acceptance tests plus existing workforce tests on the exact candidate head.
