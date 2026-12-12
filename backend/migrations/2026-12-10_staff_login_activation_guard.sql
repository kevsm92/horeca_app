-- Prevent credentials being enabled for onboarding/suspended/offboarded staff.
-- Apply after 2026-12-10_staff_identity.sql. This SQLite invariant does not
-- replace authenticated routes, password hashing, authorization or session control.
CREATE TRIGGER staff_login_insert_requires_active_member
BEFORE INSERT ON staff_login
WHEN NOT EXISTS (
    SELECT 1 FROM staff_member
    WHERE staff_member_id = NEW.staff_member_id
      AND venue_id = NEW.venue_id
      AND employment_state = 'active'
)
BEGIN
    SELECT RAISE(ABORT, 'staff login requires active membership');
END;

CREATE TRIGGER staff_login_enable_requires_active_member
BEFORE UPDATE OF disabled_at_utc ON staff_login
WHEN NEW.disabled_at_utc IS NULL
 AND NOT EXISTS (
    SELECT 1 FROM staff_member
    WHERE staff_member_id = NEW.staff_member_id
      AND venue_id = NEW.venue_id
      AND employment_state = 'active'
 )
BEGIN
    SELECT RAISE(ABORT, 'staff login requires active membership');
END;

CREATE TRIGGER staff_member_deactivation_requires_disabled_login
BEFORE UPDATE OF employment_state ON staff_member
WHEN NEW.employment_state <> 'active'
 AND EXISTS (
    SELECT 1 FROM staff_login
    WHERE staff_member_id = OLD.staff_member_id
      AND venue_id = OLD.venue_id
      AND disabled_at_utc IS NULL
 )
BEGIN
    SELECT RAISE(ABORT, 'disable staff login before changing employment state');
END;
