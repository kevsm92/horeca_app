# 2026-12-21 — DST resolution policy for recurring availability previews

## Decision

Recurring weekly availability is stored as local wall-clock time plus the employee's IANA timezone. Date applicability is already implemented, while the roster-preview boundary intentionally refuses to turn wall-clock values into instants. This increment records the safe resolution policy required before that consumer is implemented.

**Policy: unresolved by default; no implicit DST fold choice.** The preview must not manufacture a UTC instant when a local time is nonexistent or ambiguous.

## Resolution outcomes

For each applicable local start and end boundary, classify the wall time using the named IANA zone:

- `unique`: exactly one valid instant exists; the preview may use that instant and preserve the original local value, zone and UTC offset.
- `nonexistent`: no instant exists during a spring-forward gap; return `preference_unresolved` with reason `dst_gap`.
- `ambiguous`: two instants exist during a fall-back fold; return `preference_unresolved` with reason `dst_fold_requires_review`.
- `invalid_zone_or_value`: invalid timezone or malformed local value; return a validation failure, never a fallback to server timezone.

A boundary pair is resolvable only when both boundaries are unique and the resulting end instant is later than the start instant. If either boundary is unresolved, do not emit a partial interval.

## Human review contract

A manager may inspect the original preference and choose a roster shift independently. The system must not silently choose fold 0/fold 1, shift the wall time forward through a gap, or treat unresolved preferences as clear. Any explicit future resolution must be a separate, attributable, revision-bound review record; it must not mutate the employee's preference or roster automatically.

The employee's preference remains advisory. `preference_clear` means only that no recorded preference conflict was established; it is not proof of availability, consent, or a working-time compliance decision.

## Required tests before implementation

1. Ordinary winter and summer dates in Europe/Brussels produce one instant per boundary and preserve the corresponding offset.
2. Spring gap start and spring gap end each produce `preference_unresolved/dst_gap`.
3. Autumn fold start and autumn fold end each produce `preference_unresolved/dst_fold_requires_review`.
4. A pair with one unique and one unresolved boundary emits no partial interval.
5. Invalid IANA zone and malformed wall-clock values fail closed.
6. Result is independent of host operating-system timezone.
7. No path silently chooses fold 0, fold 1, or shifts a nonexistent time.
8. Source preference ID, revision, effective dates and timezone survive into the preview annotation.
9. No preview outcome mutates shift data or preference state.

## Boundaries

This is a policy specification, not an implementation or legal interpretation. No real staff data, employee tracking, attendance inference, mobile punches, notifications, payroll effect, public API or deployment is introduced. Validate roster decisions against applicable Belgian working-time rules and agreements separately.
