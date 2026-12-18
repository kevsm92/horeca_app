# Staff availability declarations — contract slice

**Status:** architecture specification; not an implemented or enabled workflow  
**Scope:** employee-submitted availability windows for manager roster planning. This does not create shifts, approve leave, record attendance, or change payroll.

## Purpose

Capture when a fictional staff member says they are available or unavailable for scheduling. Keep the declaration separate from the manager-authored roster and from legally protected absence records. Availability is planning input, not a guarantee of work and not a performance signal.

## Proposed record

A future implementation should persist one immutable declaration revision with:

- `id`: opaque stable identifier;
- `venue_id`: server-derived venue scope, never accepted as authority from the client;
- `staff_id`: venue-scoped staff identity;
- `kind`: `available` or `unavailable`;
- `starts_at`, `ends_at`: timezone-aware instants, with `ends_at > starts_at`;
- `venue_timezone`: IANA timezone used to interpret roster display and local entry;
- `note`: optional short operational note, length-limited; do not solicit diagnosis or sensitive personal details;
- `created_at`, `created_by`, `revision`: provenance and optimistic concurrency metadata;
- `supersedes_id`: prior revision when an employee changes a declaration.

Store instants in UTC and retain the IANA zone used at entry. Do not model a recurring weekly rule in this first slice; explicit dated intervals avoid ambiguous DST expansion.

## Invariants

1. Authenticated identity determines the staff principal. A staff member may create and read only their own declarations; a manager may read declarations only within venues for which the manager has an explicit scheduling grant.
2. Venue scope is resolved by the server from the authorized principal and selected venue membership. A client-supplied `venue_id` must not widen access.
3. Intervals are half-open `[starts_at, ends_at)`; adjacent intervals do not overlap. Reject zero/negative duration and invalid timezone identifiers.
4. An update creates a new revision with a compare-and-swap expected revision. A stale write returns a conflict and never silently overwrites a newer declaration.
5. Availability declarations never mutate published shifts, clock punches, break records, absence status, wages, or payroll exports.
6. Keep only the minimum note data. No diagnosis, health inference, employee ranking, automated discipline, or adverse action may be derived from availability.
7. Manager roster tooling may display conflicts as planning warnings, but a manager remains responsible for review and any roster change must use the separate roster authorization and audit path.

## Minimal API shape when the authenticated Python API exists

- `POST /api/v1/me/availability`: create a dated declaration; derive staff and venue scope server-side.
- `GET /api/v1/me/availability?from=...&to=...`: employee's own declarations only.
- Manager read endpoint should be separately authorized and venue-scoped; do not reuse the self-service route with a client-selected staff identifier.

All endpoints must require the existing authenticated session and explicit permission checks. Do not expose this contract publicly until session security, CSRF protections for cookie-authenticated writes, venue isolation, and negative authorization tests are implemented.

## Focused acceptance tests required before implementation is enabled

- employee A cannot read or create declarations for employee B, including by tampering with identifiers;
- manager from venue A cannot read venue B declarations;
- malformed timestamps, unknown timezone, and non-positive intervals are rejected;
- adjacent intervals are accepted; overlapping declarations of the same kind are either rejected or explicitly represented as separate declarations without double-counting;
- stale expected revision returns conflict and preserves the latest record;
- declaration changes do not modify shift, attendance, break, absence, or payroll tables;
- notes are length-limited and validation rejects fields intended for health diagnoses.

## Explicit non-goals and dependencies

No recurring availability rules, shift swaps, leave approval, mobile clock-in, attendance inference, notifications, or employee scoring in this increment. Implementation depends on verified staff identity, venue membership, authenticated Python HTTP routing, RBAC, audit persistence, and migration/test conventions. Those source components could not be inspected in this run, so this document is not evidence that any endpoint or database table exists.
