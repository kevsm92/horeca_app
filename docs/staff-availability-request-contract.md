# Staff availability requests — bounded domain contract

Status: design increment; not an enabled HTTP endpoint. Synthetic data only.
Scope: employee-submitted availability preferences for future roster planning. This is not a shift swap, leave request, punch, or attendance record.

## Aggregate

`AvailabilityRequest`
- `id`: server-generated opaque identifier
- `venue_id`: server-derived tenant scope; never accepted as authority from request JSON
- `staff_id`: authenticated staff principal, or manager-selected staff only with an explicit roster-management grant
- `effective_from`, `effective_until`: ISO-8601 local dates, inclusive; venue timezone is resolved from trusted venue configuration
- `weekly_windows`: zero or more weekday windows with local start/end times; overnight windows are represented by an explicit next-day end, not ambiguous ordering
- `kind`: `PREFERENCE` or `UNAVAILABLE`; no medical or diagnostic reason field
- `status`: `SUBMITTED`, `WITHDRAWN`, or `SUPERSEDED`
- `revision`: monotonically increasing server revision
- `created_at`, `updated_at`: server-generated timezone-aware UTC instants

## Invariants

1. A request is scoped to the principal's venue membership; a caller-supplied venue identifier is ignored/rejected.
2. Staff can create, read, and withdraw only their own requests. Managers with a dedicated roster permission can read requests for their venue; any manager-authored correction records the acting principal.
3. Requests do not alter published shifts, clock-in state, payroll, absence records, or wage calculations.
4. Date ranges must be ordered and bounded by a configurable planning horizon. Weekday windows must be valid; zero-length intervals are rejected.
5. Updates use an expected revision. A stale revision returns a conflict and leaves the stored request unchanged.
6. Withdrawal is a state transition, not deletion; provenance is retained under the venue's approved retention policy.
7. No diagnosis, health inference, free-text sensitive explanation, employee score, or disciplinary consequence is stored or derived.

## Suggested Python service boundary

- `submit_availability(principal, payload)`
- `list_my_availability(principal, date_range)`
- `list_venue_availability(manager_principal, date_range)`
- `withdraw_availability(principal, request_id, expected_revision)`

Each operation must obtain venue and staff identity from the authenticated principal and trusted membership store. The service layer must not accept an arbitrary tenant ID as an authorization decision. Keep persistence transactional; enforce the revision compare-and-swap in the same transaction as the update.

## Minimal acceptance tests before implementation is exposed

- employee A cannot read, revise, or withdraw employee B's request;
- venue A manager cannot read venue B requests;
- a scheduled shift or actual punch is unchanged after submit/withdraw;
- invalid date ranges, invalid weekday/time windows, and zero-length windows fail closed;
- stale expected revision conflicts without partial mutation;
- UTC audit instants remain timezone-aware across a Europe/Brussels daylight-saving transition;
- withdrawal preserves the prior revision/provenance;
- payloads reject `venue_id`, diagnosis, and unsupported free-text fields rather than trusting them.

## Dependencies and release gate

Requires verified staff identity/membership, manager RBAC, venue timezone configuration, transactional persistence, and an append-only audit mechanism. No public API should be added until authentication, CSRF/browser-origin defenses, venue isolation, authorization, secret hygiene, and focused negative tests are verified. No notifications are sent; no external calendar or payroll integration is invoked.

This contract is an internal planning input, not a statement of Belgian employment-law compliance. Validate applicable work rules, collective agreements, employee transparency, access rights, retention, and GDPR basis with qualified reviewers before enabling it for real workers.
