-- Explicit, venue-local bridge between the stable workforce identity and the
-- legacy venue-local staff_member used by logins, role grants and invitations.
-- Apply after staff identity and staff_venue_memberships schemas exist.
-- Never infer links from names, email addresses, or other personal attributes.
CREATE TABLE IF NOT EXISTS staff_identity_venue_member_map (
 mapping_id TEXT NOT NULL UNIQUE CHECK(length(trim(mapping_id))>0),
 business_id TEXT NOT NULL CHECK(length(trim(business_id))>0),
 venue_id TEXT NOT NULL CHECK(length(trim(venue_id))>0),
 staff_identity_id TEXT NOT NULL CHECK(length(trim(staff_identity_id))>0),
 staff_member_id TEXT NOT NULL CHECK(length(trim(staff_member_id))>0),
 created_at_utc TEXT NOT NULL CHECK(length(trim(created_at_utc))>0),
 created_by_actor_id TEXT NOT NULL CHECK(length(trim(created_by_actor_id))>0),
 reason_code TEXT NOT NULL CHECK(reason_code IN ('MANAGER_VERIFIED','LEGACY_RECONCILIATION')),
 PRIMARY KEY(business_id,venue_id,staff_identity_id),
 UNIQUE(venue_id,staff_member_id),
 FOREIGN KEY(business_id,venue_id,staff_identity_id)
   REFERENCES staff_venue_memberships(business_id,venue_id,staff_identity_id) ON DELETE RESTRICT,
 FOREIGN KEY(staff_member_id,venue_id)
   REFERENCES staff_member(staff_member_id,venue_id) ON DELETE RESTRICT
);
CREATE TABLE IF NOT EXISTS staff_identity_venue_member_map_audit (
 event_id TEXT PRIMARY KEY CHECK(length(trim(event_id))>0),
 mapping_id TEXT NOT NULL,
 business_id TEXT NOT NULL,
 venue_id TEXT NOT NULL,
 staff_identity_id TEXT NOT NULL,
 staff_member_id TEXT NOT NULL,
 action TEXT NOT NULL CHECK(action='LINKED'),
 actor_id TEXT NOT NULL CHECK(length(trim(actor_id))>0),
 occurred_at_utc TEXT NOT NULL CHECK(length(trim(occurred_at_utc))>0),
 reason_code TEXT NOT NULL CHECK(reason_code IN ('MANAGER_VERIFIED','LEGACY_RECONCILIATION')),
 FOREIGN KEY(mapping_id) REFERENCES staff_identity_venue_member_map(mapping_id) ON DELETE RESTRICT
);
CREATE TRIGGER IF NOT EXISTS staff_identity_member_map_audit_scope_guard
BEFORE INSERT ON staff_identity_venue_member_map_audit
WHEN NOT EXISTS (
 SELECT 1 FROM staff_identity_venue_member_map m
 WHERE m.mapping_id=NEW.mapping_id AND m.business_id=NEW.business_id
 AND m.venue_id=NEW.venue_id AND m.staff_identity_id=NEW.staff_identity_id
 AND m.staff_member_id=NEW.staff_member_id AND m.reason_code=NEW.reason_code
)
BEGIN SELECT RAISE(ABORT,'identity mapping audit scope mismatch'); END;
CREATE TRIGGER IF NOT EXISTS staff_identity_member_map_no_update
BEFORE UPDATE ON staff_identity_venue_member_map
BEGIN SELECT RAISE(ABORT,'identity mappings are immutable'); END;
CREATE TRIGGER IF NOT EXISTS staff_identity_member_map_no_delete
BEFORE DELETE ON staff_identity_venue_member_map
BEGIN SELECT RAISE(ABORT,'identity mappings are retained'); END;
CREATE TRIGGER IF NOT EXISTS staff_identity_member_map_audit_no_update
BEFORE UPDATE ON staff_identity_venue_member_map_audit
BEGIN SELECT RAISE(ABORT,'identity mapping audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS staff_identity_member_map_audit_no_delete
BEFORE DELETE ON staff_identity_venue_member_map_audit
BEGIN SELECT RAISE(ABORT,'identity mapping audit is append-only'); END;
