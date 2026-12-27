# 2026-12-27 — Employee own-shift self-read

## Delivered increment

A read-only Python domain projection exposes only the authenticated employee's own scheduled shifts over a bounded time window. It uses venue and staff identity from the trusted principal, filters both dimensions, converts timestamps to a requested IANA display timezone (Europe/Brussels by default), includes cross-midnight shifts that intersect the requested interval, and omits unrelated employee and venue identifiers.

The projection labels attendance as `unknown`. A roster entry is not a clock-in and must never be rendered as proof that the employee is present.

## Safeguards

- Authentication and non-empty server-derived venue/staff identities are mandatory.
- No client-supplied employee or venue selector exists in the function contract.
- Time window is positive and capped at 93 days; limit is 1–200 (booleans are rejected as integers).
- Naive timestamps, invalid intervals, missing station/status, and duplicate own shift IDs fail closed.
- Only own shifts are serialized; employee IDs, other staff, venue IDs, device metadata, and attendance/punch details are omitted.
- Read-only projection; no roster mutation, attendance write, notification, payroll effect, or mobile punch path.

## Test coverage added

Eight focused unittest cases cover self-scope, cross-venue/other-worker non-disclosure, cross-midnight intersection, out-of-window exclusion, trusted identity/authentication, invalid timestamps/windows/limits, malformed/duplicate shift records, and source immutability.

## Integration boundary

This module is not an HTTP endpoint and does not provide persistence. The caller must obtain shifts from a trusted published-roster source and apply the authenticated employee session boundary. Before HTTP exposure, add contract tests against the actual persistence adapter and verify tenant isolation at the database query, not only in this projection. No production staff records are included.
