# Workforce milestone — employee self-service shift visibility

**Date:** 2026-12-17
**Scope:** Define the employee-owned read boundary for upcoming shifts and published roster details. This is a design contract, not an implemented or exposed API.

## Context and verified starting point

The current develop README describes a framework-neutral operational KPI slice. It explicitly says that no public HTTP endpoint is exposed and that authentication, RBAC, venue resolution, and live source adapters remain release-gated. The repository initialization commit also warns that historical sprint archives are not present in that commit. Do not infer that a complete staff API or verified test suite exists from earlier sprint reports.

## Employee self-service read contract

An employee may read only their own published shift assignments and associated station/venue labels needed to understand where and when they are expected to work.

1. Resolve employee identity from the authenticated server-side principal; never accept an employee ID as authority from a query parameter or request body.
2. Resolve venue membership from trusted server-side membership data and reject inactive/offboarded memberships.
3. Filter shifts by both resolved employee identity and authorized venue membership in the storage query itself.
4. Return only published shifts. Draft roster revisions and manager-only notes are excluded.
5. Include stable shift ID, venue-local start/end timestamps with IANA timezone, station label, publication revision, and clear status. A scheduled shift is not evidence that the employee has clocked in.
6. Return an empty collection for a valid employee with no upcoming published shifts; do not fabricate shifts or operational presence.
7. Exclude pay rates, absence reasons, other employees' details, manager notes, and private HR records.

## Proposed response shape

```json
{
  "schema_version": 1,
  "items": [
    {
      "shift_id": "synthetic-shift-001",
      "starts_at": "2026-12-18T09:00:00+01:00",
      "ends_at": "2026-12-18T17:00:00+01:00",
      "timezone": "Europe/Brussels",
      "station": "Kitchen",
      "roster_revision": 3,
      "status": "published"
    }
  ]
}
```

The example is fictional. Timestamps must be generated from stored instants and the venue's configured IANA timezone; ambiguous/nonexistent local times require explicit handling at shift creation, not silent normalization at read time.

## Required negative and boundary tests before implementation is exposed

- Employee A cannot read Employee B's shifts, even within the same venue.
- A principal without an active employee membership receives an authorization failure.
- A principal belonging to Venue A cannot enumerate Venue B shifts by changing any client-supplied identifier.
- Draft and superseded/unpublished roster revisions are not returned.
- Scheduled status never implies a clock-in/presence event.
- Empty upcoming schedule returns 200 with an empty items array.
- Response excludes pay, sickness/absence details, manager notes, and unrelated staff fields.
- Venue timezone and offset are preserved across daylight-saving transitions.

## Implementation and release gates

This contract must be implemented in the existing Python application/storage layer after its actual framework, schema, session principal, membership model, and migration conventions are inspected. Keep it private/offline until authentication, server-derived tenant isolation, employee-self authorization, CSRF/session controls for browser clients, secret hygiene, and focused negative tests pass. No mobile punch flow is introduced; time capture remains kiosk-only. Use synthetic staff and shifts only.

No external notifications, payroll exports, payment services, deployment, or paid infrastructure are part of this milestone.