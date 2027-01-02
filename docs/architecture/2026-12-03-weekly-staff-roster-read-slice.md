# Weekly staff roster read slice — 2026-12-03

This increment adds a Python-only, venue-scoped weekly roster projection for the
manager dashboard workstream. It is intentionally read-only: it does not create,
edit, publish, notify, or infer attendance.

## Contract

- Input is one trusted venue identifier, a Monday week start, staff records, and
  scheduled shifts.
- Output covers Monday through Sunday.
- Staff with no scheduled shift receive an explicit empty/off roster entry.
- Multiple shifts per staff member are preserved.
- Cross-midnight shifts are retained on both affected calendar days.
- Shift times must be timezone-aware and ordered.
- Staff and shifts from another venue fail closed.
- An unknown staff reference fails validation.

## Attendance boundary

A roster entry is a schedule fact only. It must not be interpreted as clocked-in,
present, late, or absent. Actual attendance remains a separate kiosk-derived
event stream.

## Synthetic-data boundary

The module contains no production worker records, HTTP listener, external
notification, payroll output, or deployment configuration.
