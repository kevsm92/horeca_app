# Workforce foundation: venue-scoped staff identity (ADR)

**Status:** proposed domain contract; not an enabled authentication or HR system  
**Date:** 2026-12-10  
**Scope of this increment:** staff identity and role-grant boundary only. No login endpoint, roster mutation, punch capture, or real employee data is introduced.

## Decision

A staff member is a venue-owned operational identity. Authentication identity is a separate principal. Link them only through an explicit, revocable membership record; never treat a submitted venue ID, email address, or staff ID as proof of tenant membership.

### Relational contract

SQLite-oriented logical schema (types are illustrative):

- `venues(id TEXT PRIMARY KEY)`
- `staff_members(id TEXT PRIMARY KEY, venue_id TEXT NOT NULL, display_name TEXT NOT NULL, employment_status TEXT NOT NULL CHECK (employment_status IN ('active','inactive','offboarded')), created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(venue_id,id), FOREIGN KEY(venue_id) REFERENCES venues(id))`
- `auth_principals(id TEXT PRIMARY KEY, issuer TEXT NOT NULL, subject TEXT NOT NULL, UNIQUE(issuer,subject))`
- `staff_memberships(id TEXT PRIMARY KEY, venue_id TEXT NOT NULL, staff_id TEXT NOT NULL, principal_id TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('active','revoked')), created_at TEXT NOT NULL, revoked_at TEXT, UNIQUE(venue_id,staff_id,principal_id), FOREIGN KEY(venue_id,staff_id) REFERENCES staff_members(venue_id,id), FOREIGN KEY(principal_id) REFERENCES auth_principals(id), CHECK((status='active' AND revoked_at IS NULL) OR (status='revoked' AND revoked_at IS NOT NULL)))`
- `staff_role_grants(id TEXT PRIMARY KEY, venue_id TEXT NOT NULL, staff_id TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('staff','shift_lead','manager','owner')), granted_by_principal_id TEXT NOT NULL, granted_at TEXT NOT NULL, revoked_at TEXT, FOREIGN KEY(venue_id,staff_id) REFERENCES staff_members(venue_id,id), FOREIGN KEY(granted_by_principal_id) REFERENCES auth_principals(id), CHECK(revoked_at IS NULL OR revoked_at >= granted_at))`

All timestamps must be timezone-aware ISO-8601 instants. Venue-local display and roster boundaries are derived from the venue's configured IANA timezone; they are not stored as naive timestamps. Role grants are append-only in practice: revoke by setting `revoked_at`, never rewrite who granted a role or when.

## Authorization invariants

1. Resolve the authenticated principal from the server-validated session.
2. Resolve an active staff membership and venue from trusted server-side context.
3. Apply role checks after venue resolution; reject caller-supplied venue selectors that disagree with the resolved venue.
4. Every staff query/update is constrained by `venue_id` and staff ID in the same SQL predicate. Composite foreign keys prevent cross-venue references even if application validation regresses.
5. Offboarding revokes memberships and future role grants transactionally. Historical shift/punch records remain attributable; they are not deleted as a side effect.
6. Staff self-service reads are limited to the linked staff identity. Manager access requires an active manager/owner grant in that same venue.
7. No mobile punch flow is implied: attendance capture remains kiosk-only per product direction.

## Data minimization and lifecycle

Use fictional names in fixtures. Do not collect home addresses, personal phone numbers, national identifiers, bank details, diagnoses, or free-form sensitive notes in this foundation. Absence extensions must store dates/status only and live behind a separately reviewed HR permission boundary. Deactivation is not deletion of audit provenance. Retention and erasure rules require a documented Belgian employment/GDPR review before production data is admitted.

## Required focused tests before implementation is exposed

- A principal with no active membership is denied.
- A revoked membership is denied even when the principal has a valid session.
- A manager grant in venue A cannot read or mutate venue B staff.
- A staff principal can read only its own staff record.
- Cross-venue staff membership and role-grant inserts fail composite foreign-key constraints.
- Offboarding revokes access atomically and preserves historical attribution.
- Invalid role names and naive timestamps are rejected.
- Concurrent grant revocation and authorization must fail closed (no stale cached privilege).

## Explicit non-goals / release gates

This document does not establish that the current Python app has an HTTP authentication stack, session/CSRF controls, migrations, or RBAC middleware. Those must be inspected and tested against the actual source before implementing or exposing endpoints. No public backend, real staff records, payroll, monitoring, external communications, or additional spend is authorized by this increment.
