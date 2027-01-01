# Staff identity-to-membership mapping foundation — 2027-01-02

## Milestone

Add a durable, venue-scoped, explicitly reviewed bridge between the stable staff_identity_id used by the newer workforce membership lifecycle and the venue-local staff_member_id referenced by legacy login, role-grant and invitation tables. This is a prerequisite for safe cross-venue transfer, not the transfer operation itself.

## Persistence contract

- Unique by (business_id, venue_id, staff_identity_id) and by (venue_id, staff_member_id).
- Composite foreign keys require an existing membership in the same business/venue and a legacy staff member in that exact venue.
- Creation requires an explicit reason: MANAGER_VERIFIED or LEGACY_RECONCILIATION.
- No matching by display name, email, phone, or other personal attributes. No automatic migration or bulk linking.
- Each mapping is immutable and has a separate append-only LINKED provenance event with actor, UTC timestamp and reason.
- No health, absence, payroll, bank, credential or contact fields are copied.

## Implemented files

- backend/migrations/2027-01-02_staff_identity_venue_mapping.sql
- backend/test_staff_identity_venue_mapping.py

The migration is additive and assumes the existing staff_venue_memberships and staff_member schemas have already been applied. It does not rewrite existing data or alter existing login/grant/invitation rows.

## Verification

Focused tests cover valid linkage, missing or cross-venue targets, business-scope mismatch, uniqueness in both directions, append-only mapping/audit records, and audit-to-mapping consistency. CI is the execution authority for this commit; no local test result is claimed.

## Boundaries and next dependency

This is a persistence primitive only. No HTTP endpoint, authorization service, automatic identity reconciliation, transfer command, role revocation, session revocation or outbox event is added. A future manager-facing service must authenticate the actor, derive both venues and business from trusted state, prove authority in both venues, require explicit human identity verification, and insert mapping plus audit in one transaction. Only after canonical mapping is available should the atomic transfer command be implemented and tested for rollback, concurrency, idempotency, and no privilege copying.
