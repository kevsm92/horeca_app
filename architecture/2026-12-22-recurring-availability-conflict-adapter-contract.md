# 2026-12-22 — recurring availability conflict adapter contract

## Increment

Define the next safe integration seam between the recurring-preference DST resolver and the existing one-off availability/shift overlap projection. This is a contract only; no third conflict algorithm or roster mutation is introduced.

## Canonical flow

1. Authenticate the employee or manager at the service boundary and derive venue/staff scope from the trusted principal. Never authorize from a preference payload's venue or employee fields.
2. Select only active recurring preferences applicable to the requested local calendar date and venue. Preserve preference ID and revision.
3. Resolve the occurrence with `resolve_preference_occurrence`. If it returns no occurrence, omit it. If it returns `preference_unresolved`, surface a review-required annotation with its reason and do not manufacture an interval.
4. For a resolved occurrence, pass the UTC start/end instants to the existing `find_availability_shift_overlaps` boundary using trusted, same-venue, same-employee shift rows. Do not copy its interval algorithm into a new module.
5. Keep preference kind semantics explicit: `unavailable` overlaps are potential scheduling conflicts; `preferred` overlaps are informational alignment, not a conflict or availability guarantee. Neither kind is attendance, leave, a published shift, or proof that a person can work.
6. Return only minimal overlap facts and source provenance (preference ID/revision, occurrence date, IANA zone, shift ID, UTC overlap bounds). A preview is advisory and never authorizes save or publish.

## Required focused tests before implementation

- Same employee, same venue, UTC-overlapping unavailable occurrence => review-required conflict with exact overlap.
- Preferred occurrence => informational match, not a blocking conflict.
- Adjacent half-open intervals => no overlap.
- Other venue and other employee shifts => no disclosure and no conflict.
- Spring DST gap and autumn DST fold => unresolved annotation; no partial interval and no call to the overlap checker.
- Expired, inactive and non-applicable preferences => no occurrence.
- Invalid/missing shift source => unavailable/error state, never silently treated as an empty shift list.
- Preference revision is retained so a stale preview can be discarded after an edit.

## Persistence and authorization boundary

The adapter is read-only. A later roster write must independently re-read current preferences and shifts inside its transaction, enforce manager RBAC and expected roster revision, recheck conflicts under the transaction/locking strategy, and append an audit event. Preview output must not be accepted as a persistence authorization token.

## Legal, privacy and fairness boundary

Availability preferences are employee-provided planning inputs, not evidence of absence or non-cooperation. Do not collect reasons or diagnoses, infer health, rank staff, penalize employees, adjust wages, or notify third parties. Human review remains mandatory. Validate actual Belgian working-time rules, the applicable PC/CP 302 collective agreements, contracts and work regulations separately before enforcing any legal limit. The current public sector references include the FPS Employment PC 302 scope and the 2026 sector wage/working-time index; these do not replace venue-specific legal review:
- https://public-search.werk.belgie.be/website-download-service/responsability/30200/nl
- https://www.hetacv.be/docs/default-source/acv-csc-docsitemap/6000-centrales/6330-acv-voeding-en-diensten---sporta-csc-alimentation-et-services---sporta/6430-sectoren-%28overzicht-met-links%29-secteurs-%28aper%C3%A7u-avec-liens%29/horeca---pc-302/lonen-2026.pdf

## Verification status

This document is an implementation contract only. No source code or tests were changed or executed in this increment. Existing DST resolver and one-off overlap tests were inspected on `develop`; implementation and focused tests remain pending. No production data, external integrations, paid services or public deployment are involved.
