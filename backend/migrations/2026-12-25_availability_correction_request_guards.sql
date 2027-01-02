-- Enforce correction-request lifecycle invariants at the SQLite boundary.
-- Pending requests are immutable proposals; the only permitted update is one
-- pending -> approved/rejected decision. Request rows are retained for audit.
CREATE TRIGGER IF NOT EXISTS staff_availability_correction_request_guard_update
BEFORE UPDATE ON staff_weekly_availability_correction_request
WHEN OLD.status <> 'pending'
  OR NEW.venue_id <> OLD.venue_id
  OR NEW.request_id <> OLD.request_id
  OR NEW.preference_id <> OLD.preference_id
  OR NEW.employee_id <> OLD.employee_id
  OR NEW.requested_by <> OLD.requested_by
  OR NEW.base_revision <> OLD.base_revision
  OR NEW.requested_local_start <> OLD.requested_local_start
  OR NEW.requested_local_end <> OLD.requested_local_end
  OR NEW.reason <> OLD.reason
  OR NEW.created_at_utc <> OLD.created_at_utc
  OR NEW.status NOT IN ('approved','rejected')
  OR NEW.reviewed_by IS NULL
  OR NEW.reviewed_at_utc IS NULL
BEGIN
    SELECT RAISE(ABORT, 'correction request lifecycle is immutable');
END;

CREATE TRIGGER IF NOT EXISTS staff_availability_correction_request_no_delete
BEFORE DELETE ON staff_weekly_availability_correction_request
BEGIN
    SELECT RAISE(ABORT, 'correction request records are retained for audit');
END;
