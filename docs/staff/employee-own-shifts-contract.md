# Employee self-service: own shifts read contract

Status: design increment; not an enabled HTTP endpoint.

## Scope

Define the smallest employee-facing read capability for a worker to view their own scheduled shifts. This is deliberately separate from manager roster reads and from clock-in/out. It uses synthetic identities only until authentication, venue resolution, and employee-to-account linking are implemented and tested.

## Contract

Proposed versioned route: `GET /api/v1/me/shifts?from=YYYY-MM-DD&to=YYYY-MM-DD`.

The server MUST derive the employee and venue from the authenticated session. The request MUST NOT accept `employee_id`, `staff_id`, or `venue_id` as authority-bearing selectors. Date filters are inclusive local calendar dates in the venue's configured IANA timezone; reject malformed dates, inverted ranges, and ranges larger than 31 days.

Successful response (illustrative synthetic shape):

```json
{
  "data": [
    {
      "shift_id": "shift_demo_001",
      "starts_at": "2026-12-21T09:00:00+01:00",
      "ends_at": "2026-12-21T17:00:00+01:00",
      "venue_timezone": "Europe/Brussels",
      "station": "Front of house",
      "role": "Server",
      "status": "scheduled"
    }
  ],
  "meta": {
    "range_start": "2026-12-21",
    "range_end": "2026-12-27",
    "source": "synthetic"
  }
}
```

Allowed shift status values for this read model: `scheduled`, `published`, `cancelled`. Attendance is not inferred from a scheduled shift and is intentionally excluded from this first slice. A later attendance view must use separately recorded, authorized kiosk punch events and distinguish scheduled from actually present.

## Authorization and privacy invariants

- Require a valid authenticated employee session; anonymous requests receive 401.
- Resolve employee identity and venue membership on the server. Never trust a client-supplied identity or tenant selector.
- Query only shifts whose employee foreign key matches the session identity AND whose venue matches the server-resolved tenant.
- Return only the caller's own shift, role and station details; no colleague names, contact details, pay, absence reason, manager notes, or private HR attributes.
- A valid account in another venue must not reveal whether a shift exists (consistent 404/empty policy); cross-tenant identifiers must never broaden the query.
- Manager roster permissions do not implicitly grant employee self-service access, and employee access does not grant roster mutation.
- Log security-relevant access outcomes without logging session secrets or unnecessary HR data.

## Validation cases required before implementation is exposed

1. Unauthenticated request is rejected.
2. Employee A receives only A's shifts, including when a caller supplies a forged employee or venue selector (which must be ignored or rejected).
3. Employee B in the same venue cannot read A's shifts by guessing a shift ID.
4. Employee A in venue X cannot read venue Y records.
5. A manager-only role without employee self-service linkage cannot impersonate an employee.
6. Date parsing, inclusive boundaries, DST transitions, cross-midnight shifts, invalid ranges, and the 31-day limit are deterministic.
7. Cancelled shifts are represented explicitly, not silently deleted or represented as attendance.
8. Response schema contains no pay, diagnosis, contact, or manager-only fields.

## Implementation gate

This contract is not permission to expose a route. Implement only after the repository's actual Python HTTP framework, session middleware, server-derived tenant resolver, employee-account mapping, and RBAC policy have been inspected. Add route-level tests using the real middleware stack before connecting a UI. Keep the application offline/local until authentication, CSRF/origin defenses, tenant isolation, authorization, secret hygiene, and relevant tests are verified.

## Out of scope

No mobile punches (attendance remains kiosk-only), payroll, wage estimates, leave/absence diagnosis, employee scoring, notifications, external integrations, production data, or deployment. No real staff communications are sent.
