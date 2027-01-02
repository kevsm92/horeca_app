# Frontend recurring availability read boundary — 24 December 2026

## Scope and ownership

The manager weekly roster is the first frontend consumer considered for recurring employee availability. This document and its parser define a **proposed frontend JSON projection only**. They do not add an HTTP route, activate a backend, or claim that a connected service exists.

The Python domain and persistence remain authoritative. Current source inspected on `develop` includes:

- `backend/staff_recurring_availability.py` and related date/DST/revision modules;
- `backend/recurring_availability_store.py`, an atomic SQLite store;
- `backend/migrations/2026-12-24_recurring_weekly_availability.sql`;
- `backend/weekly_roster.py`, a synthetic-only projection that explicitly reports attendance as unavailable.

The store's `list_preferences` function returns persistence rows; it is not an HTTP/JSON API. No FastAPI/Flask application or mounted recurring-availability endpoint was verified. Do not invent a URL or connect the React app directly to SQLite/storage modules.

## Proposed read response, version 1

A future authenticated Python HTTP response may project the persisted records into this named JSON envelope:

```json
{
  "version": "1",
  "venue": { "id": "venue-from-authenticated-context" },
  "employee": { "id": "employee-in-authorized-scope" },
  "timezone": "Europe/Brussels",
  "preferences": [
    {
      "preference_id": "opaque-id",
      "weekday": 1,
      "local_start": "09:00",
      "local_end": "17:00",
      "timezone_name": "Europe/Brussels",
      "starts_on": "2026-12-01",
      "ends_on": null,
      "label": "Availability preference",
      "status": "active",
      "revision": 1
    }
  ]
}
```

This shape is a frontend expectation, not a claim about an existing endpoint. The actual Python API owner must approve the response shape, route, authorization policy, pagination and cache behavior before integration.

## Frontend validation

`frontend/src/recurringAvailabilityContract.js` validates the version, trusted expected venue/employee context, identifiers, weekday, local-time strings, IANA timezones, effective-date syntax, status and positive revision. It preserves revoked records and source revisions for provenance. It does not infer applicability to a roster date, expand recurrence, resolve DST, determine conflicts, or decide whether a shift may be published.

Expected venue and employee IDs must be supplied by trusted authenticated application context and authorized staff selection. A client-side equality check is only response-integrity protection; it is not authorization or tenant isolation.

## Roster presentation rules

When an authorized Python read becomes available:

- Render employee-declared preferences separately from scheduled shifts and actual attendance.
- Label them as preferences, not guaranteed availability or approved leave.
- Preserve the source revision and effective-date information.
- Do not silently hide unknown or malformed records; show a deliberate unavailable/error state.
- A preference match is advisory; it is not a shift, attendance event, conflict verdict, or publication block.
- Revoked preferences must not appear as active roster guidance.
- Do not collect reasons, diagnoses, health details or other sensitive explanations.
- Do not create browser-side persistence or duplicate Python recurrence/DST/conflict rules.

Until an authenticated Python endpoint and contract are verified, the roster must show no live availability claims. Any local examples must be explicitly synthetic.

## Runtime architecture

React remains a client-rendered static SPA. Vite/npm/Node are build and test tooling only. The existing Python application is the sole runtime API and persistence owner. No Node server, API proxy/BFF, second database, polling loop, deployment, notification or write activation is introduced.

## Verification

Focused parser tests cover valid and empty responses, revoked provenance, venue/employee mismatch, required trusted context, malformed fields, duplicate identity and unknown versions. They are structural frontend contract tests with synthetic payloads; they do not prove an API exists or replace Python domain tests.
