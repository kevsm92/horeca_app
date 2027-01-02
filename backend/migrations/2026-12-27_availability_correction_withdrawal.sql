-- Additive, append-only employee withdrawal marker for pending correction requests.
CREATE TABLE IF NOT EXISTS staff_weekly_availability_correction_withdrawal (
 event_id TEXT PRIMARY KEY CHECK(length(trim(event_id))>0),
 venue_id TEXT NOT NULL, request_id TEXT NOT NULL, employee_id TEXT NOT NULL,
 withdrawn_at_utc TEXT NOT NULL, UNIQUE(venue_id,request_id),
 FOREIGN KEY(venue_id,request_id)
 REFERENCES staff_weekly_availability_correction_request(venue_id,request_id) ON DELETE RESTRICT
);
CREATE TRIGGER IF NOT EXISTS staff_weekly_availability_correction_withdrawal_no_update
BEFORE UPDATE ON staff_weekly_availability_correction_withdrawal
BEGIN SELECT RAISE(ABORT,'correction withdrawal is append-only'); END;
CREATE TRIGGER IF NOT EXISTS staff_weekly_availability_correction_withdrawal_no_delete
BEFORE DELETE ON staff_weekly_availability_correction_withdrawal
BEGIN SELECT RAISE(ABORT,'correction withdrawal is retained for audit'); END;
