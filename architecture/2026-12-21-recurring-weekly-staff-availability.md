# 2026-12-21 — Recurring weekly staff availability preferences

## Scope

Add a pure-Python domain slice for an employee's recurring, same-day weekly
availability preference. This complements the existing one-off,
venue-scoped availability request model; it does not duplicate its manager
review transaction or the roster's conflict projection.

## Contract

- The caller supplies an authenticated principal; venue, employee and actor
  identifiers are taken only from that trusted principal.
- Weekday uses ISO/Python numbering (Monday=0 through Sunday=6).
- Wall-clock start/end values are local naive `time` values paired with a
  validated IANA timezone identifier. Overnight windows are intentionally
  rejected in this first increment.
- Effective dates are calendar dates. An omitted end date means no planned
  expiry; the record remains editable/revocable through a future revisioned
  lifecycle operation.
- Output is a preference, not a shift, availability guarantee, attendance
  fact, contractual term or working-time compliance determination.
- A creation event records the trusted actor and UTC server timestamp.

## Persistence and integration gates

The caller must atomically persist the template and append-only event, enforce
venue-scoped unique IDs/idempotency, and add optimistic revision checks for
subsequent edits or revocation. No HTTP route, database adapter, employee
notification, roster mutation or automatic conflict penalty is introduced.
Roster planning may consume these preferences as advisory inputs only.
The downstream date-expansion layer must resolve each occurrence with the
stored IANA zone and explicitly handle DST gaps/folds; this module does not
invent an instant from a recurring wall-clock value.

## Privacy and legal boundary

Only the employee's own preference is created here. Do not collect a reason,
diagnosis or other sensitive explanation. Managers must not treat a preference
as proof of availability or absence, and no automated discipline or wage
adjustment may follow from it. Validate applicable Belgian working-time rules,
contracts and collective agreements separately before using preferences to
make scheduling decisions.

## Verification

Focused local command: `python -m unittest -v backend.test_staff_recurring_availability`.
Eight tests cover principal authentication/identity, weekday and interval
validation, timezone validation, effective dates, bounded labels and UTC
event provenance. Synthetic identifiers only; no external service or spend.
