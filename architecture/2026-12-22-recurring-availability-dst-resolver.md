# 2026-12-22 — Recurring availability DST resolver

## Increment
Implement a pure read-only resolver for an already validated recurring weekly staff preference. It classifies each local boundary by round-tripping both PEP 495 folds through the preference's IANA zone. A boundary is unique only when exactly one UTC instant round-trips to the original wall time.

## Fail-closed behavior
Spring-forward gaps return `preference_unresolved/dst_gap`; autumn folds return `preference_unresolved/dst_fold_requires_review`. If either boundary is unresolved, neither endpoint is emitted. Invalid zones and malformed templates raise validation errors. A positive UTC interval is required. Results retain preference ID, revision, occurrence date and zone. Non-applicable dates return no annotation.

## Boundaries
No roster or preference mutation, implicit fold selection, gap shifting, attendance inference, manager override, API, notifications or payroll effects. Manager roster preview must still enforce authenticated venue-scoped reads before consuming this helper. Preferences remain advisory, not availability guarantees.

## Verification
Focused command: `python -m unittest -v backend.test_staff_recurring_availability_dst` (6 tests). Tests cover Brussels winter/summer offsets, spring gap, autumn fold, invalid zone, UTC/provenance and non-applicable date. Synthetic identifiers only.
