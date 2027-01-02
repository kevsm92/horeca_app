# Staff availability preferences — bounded domain contract

**Milestone:** 2026-12-21 — workforce foundations  
**Status:** specification only; no implementation or tests are claimed.  
**Fixture policy:** fictional staff and dates only.

## Purpose and boundary

Capture an employee's preferred or unavailable working intervals as scheduling input. An availability preference is not a leave request, sickness record, approved absence, contractual entitlement, or guarantee that a shift will be granted. It must not be used as a performance or disciplinary score.

## Minimal record

- `id`: opaque stable identifier.
- `venue_id`: assigned by the server from the authenticated membership, never trusted from the request body.
- `staff_id`: venue-scoped staff identity.
- `kind`: `preferred` or `unavailable`.
- `start_at`, `end_at`: timezone-aware instants; end strictly after start.
- `venue_timezone`: IANA timezone used to interpret/display local scheduling intent.
- `status`: `submitted`, `acknowledged`, `withdrawn`; do not overload this with approved leave.
- `created_at`, `updated_at`: server timestamps.
- `revision`: optimistic concurrency token for employee edits.

No free-text reason field is required. In particular, do not collect diagnoses or infer health status. If a separate lawful absence workflow is later introduced, it must have distinct restricted data access and retention rules.

## Access and lifecycle

1. An employee may create, read, amend, or withdraw only their own availability records within their authenticated venue membership.
2. A roster manager may read availability for scheduling purposes only within the manager's authorized venue. Manager access is read-only in this slice; managers do not impersonate employees or silently alter preferences.
3. The server validates that the staff identity belongs to the active venue and that intervals are valid.
4. An edit must supply the current revision. A stale revision returns a conflict and preserves the prior record.
5. Acknowledgement means the system has recorded receipt; it does not mean the preference is accepted, contractual, or guaranteed.
6. Scheduling may display conflicts to a human planner, but must not automatically penalize, rank, or reject an employee because of a preference.

## Privacy and retention

Expose only the minimum interval and status needed for roster planning. Do not expose records to other employees. Log access and changes with actor, venue, record ID, revision and server timestamp, without copying sensitive free text into logs. Define a venue-configured retention period with legal review before production; provide correction and withdrawal mechanisms consistent with the applicable retention policy.

## Focused acceptance tests required with implementation

- Employee A can create and read their own record but cannot read or modify employee B's record.
- A manager can read records only for the manager's venue; a manager from another venue receives no data.
- Forged `venue_id` and cross-venue `staff_id` are rejected.
- Invalid, naive, or reversed timestamps are rejected; DST boundary intervals retain correct instants and local display.
- Stale revision cannot overwrite a newer employee edit.
- Withdrawal is auditable and does not erase historical provenance.
- Acknowledgement is not represented as approved leave or guaranteed scheduling.
- No reason/diagnosis field is accepted or returned.
- Availability records do not create clock punches, absence events, or payroll adjustments.

## Dependencies and non-goals

Requires a verified Python staff identity model, authenticated sessions, server-derived venue membership, employee-self RBAC, manager read authorization, and an audit mechanism. No public endpoint, mobile punch flow, notification, payroll integration, or external communication is authorized by this specification. Keep all UI actions disabled until those dependencies and negative tests exist.
