# 2026-12-21 — Employee work-record read pagination contract

**Status:** bounded API design increment; not an implemented route.  
**Parent contract:** `docs/staff-self-service-record-access-contract.md`.  
**Data:** synthetic fixtures only; no public endpoint or production staff data.

## Purpose

Make the employee's own work-record view safely pageable without allowing a caller to expand the query into peer records, privileged HR fields, or an unbounded history scan. This is a read-only extension of the existing self-service contract, not a second identity or authorization model.

## Request contract

`GET /api/v1/me/work-records?from=YYYY-MM-DD&to=YYYY-MM-DD&cursor=<opaque>`

- The authenticated session determines the employee and active venue membership. No employee, staff, membership, or venue selector is accepted.
- The inclusive local-date range remains bounded to at most 31 dates, validated against the venue's configured IANA timezone.
- The server chooses a stable page size (recommended 50 combined timeline entries); clients cannot raise it.
- Cursor is opaque, integrity-protected, short-lived, and bound to the authenticated principal, resolved venue, normalized date range, sort direction, and projection version.
- Cursor contents are never trusted as authorization. Every page re-resolves membership and staff association and repeats the venue-scoped query predicate.
- Invalid, expired, tampered, cross-principal, cross-venue, or mismatched-range cursors fail closed with a validation response; do not silently restart at page one.

## Stable ordering and consistency

- Merge scheduled shifts, factual kiosk attendance events, and the employee's own correction requests into a typed timeline. Preserve each collection's distinct meaning; a shift never synthesizes an attendance event.
- Sort by authoritative UTC instant, then event type and stable record ID as deterministic tie-breakers. Records without an event instant use their server-recorded creation instant and retain an explicit type/status.
- Use keyset pagination, not offset pagination, to avoid duplicates/skips when new events arrive.
- A page sequence is a best-effort live read, not a historical snapshot. Include `generated_at` and a page watermark. If the underlying data changes between pages, document that later events may appear only after refresh; never rewrite or fabricate prior events.
- A correction request and its original event remain separate timeline entries with provenance links. The original evidence is not replaced.

## Response and privacy

Return only the fields already permitted by the parent self-service contract plus `next_cursor`, `has_more`, `generated_at`, and an explicit `projection_version`. Do not include peer staff, manager-only notes, HR case data, diagnoses, wage rates, disciplinary fields, kiosk device secrets, session identifiers, or internal cursor payloads. Redact free-text reasons from the default timeline unless the parent contract explicitly permits the employee-authored reason for that employee.

## Required focused tests before implementation

1. Unauthenticated and disabled-membership requests fail closed on every page.
2. A cursor copied from another employee or venue cannot read any record.
3. Changing date range or projection version invalidates the cursor.
4. Tampered and expired cursors are rejected without fallback.
5. Equal timestamps produce deterministic ordering using stable tie-breakers.
6. Inserting a newer event between page requests does not duplicate an already returned row; refresh exposes it.
7. Cross-midnight and DST fixtures sort by UTC instant while displaying the venue-local date/offset correctly.
8. Scheduled shifts remain distinct from clock-in/out and break events.
9. Correction entries preserve references to original immutable evidence.
10. Page size is server-bounded and the requested date span remains within 31 local dates.
11. Response serialization excludes manager, peer, health, wage, disciplinary, and credential fields.
12. Venue membership revocation between pages prevents continuation.

## Dependencies and non-goals

Implementation must reuse the actual Python session/principal resolver, venue membership resolver, staff association, query layer, and serialization conventions. Do not expose a route until those trust boundaries and CSRF/origin protections are verified. No mobile punches, payroll export, external notifications, analytics cohort queries, deployment, or paid dependency is authorized. This contract does not claim legal compliance or a production-ready employee portal.
