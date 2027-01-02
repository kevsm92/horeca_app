# Staff venue-transfer persistence compatibility gate — 2027-01-01

## Scope of this increment

A read-only source audit of the existing staff membership, role-grant, invitation, and lifecycle persistence primitives before implementing the already-specified cross-venue transfer. This is deliberately not a transfer implementation and does not expose a route.

## Verified source state on develop

Inspected at head `c64bb540e95292323b0f9d2416e8024f4f4e89ee`:

- `backend/staff_membership_store.py` defines `staff_venue_memberships` with `business_id`, `venue_id`, `staff_identity_id`, state and revision. Its event table is append-only and scoped by business + venue + membership, but its foreign key is only `membership_id`.
- `backend/staff_membership_transition_store.py` applies a single-membership transition in its own `BEGIN IMMEDIATE` transaction. It does not update a second venue membership, revoke role grants, revoke sessions, or write an outbox event.
- `backend/migrations/2026-12-10_staff_identity.sql` defines `staff_member`, `staff_login` and `staff_role_grant` against `staff_member_id` + `venue_id`. These identifiers are not the `staff_identity_id` used by the newer membership store. The grant table also has no `business_id` column.
- `backend/migrations/2026-12-10_staff_invitations.sql` similarly binds invitations to `staff_member_id` + `venue_id`, not directly to the newer membership identity.
- `backend/role_grant_policy.py` is a pure policy function, not a transactional grant-revocation store.
- `backend/employee_membership_history_read.py` is a domain read projection, not an authenticated HTTP route.

The repository already has a transfer lifecycle architecture contract, but the inspected executable primitives do not yet provide the cross-domain atomic operation it describes.

## Required compatibility work before transfer implementation

1. **Canonical identity mapping:** define and migrate an explicit, unique mapping between `staff_identity_id` and each venue-local `staff_member_id`. Do not infer identity equivalence from matching display names, email, or other personal data.
2. **Membership linkage:** add a durable venue-membership reference to the role-grant and invitation records, or introduce a rigorously constrained mapping table. Preserve existing audit rows and avoid an unsafe bulk rewrite.
3. **Business/venue integrity:** enforce that source and destination venues belong to the same business using trusted database records, not client-supplied business IDs. Add composite foreign keys or equivalent triggers where SQLite schema permits.
4. **Single transaction boundary:** provide one transfer store/service transaction that locks or serializes the staff subject, verifies source and destination revisions and manager authority for both venues, ends source membership, creates destination membership as `pending`, revokes source grants, disables/revokes source-bound sessions, and writes the outbox event. Any failure must roll back every state change.
5. **Idempotency and event integrity:** persist a transfer request key with a canonical request fingerprint and original result. Add uniqueness for membership revision events and enforce source/destination event provenance. Same-key replay must return the original result; a different key against stale state must conflict.
6. **Access re-provisioning:** never copy source role grants or activate destination login automatically. Destination activation and least-privilege grants remain separate, explicitly authorized actions.

## Acceptance tests required for the implementation

- successful same-business transfer updates both memberships, source grants, session revocation and outbox atomically;
- injected failure at each write stage rolls the entire transaction back;
- cross-business and unauthorized source/destination manager requests fail without revealing destination membership existence;
- same idempotency key replays the original result without duplicate events;
- stale source or destination revision and competing transfers conflict;
- no source grants are copied, and destination access remains denied while pending;
- event history is append-only, correctly scoped and contains no health, pay, bank or private-contact fields.

## Verification and release boundary

This increment changes documentation only. No code or test outcome is claimed. The latest inspected Python Actions run for develop head `c64bb540e95292323b0f9d2416e8024f4f4e89ee` (run 1373, started 2027-01-01 20:58:29 UTC) completed with **failure** in the repository Python test step; setup and checkout succeeded. This document does not diagnose or clear that unrelated/current-head CI failure.

No API route, public deployment, real staff data, live notifications, or paid service is introduced. Main remains the reviewed baseline and is not a target of this increment.

## Next dependency

Resolve the canonical identity mapping and shared transactional persistence boundary first. Only then implement the atomic transfer command and its failure-injection/concurrency tests. Do not treat the existing single-membership transition store as sufficient for a cross-venue transfer.
