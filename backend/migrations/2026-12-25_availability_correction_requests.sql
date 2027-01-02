-- Employee availability correction requests; approval never silently edits a preference.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS staff_weekly_availability_correction_request (
    venue_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    preference_id TEXT NOT NULL,
    employee_id TEXT NOT NULL,
    requested_by TEXT NOT NULL,
    base_revision INTEGER NOT NULL CHECK (base_revision >= 1),
    requested_local_start TEXT NOT NULL,
    requested_local_end TEXT NOT NULL,
    reason TEXT NOT NULL CHECK (length(trim(reason)) BETWEEN 1 AND 240),
    status TEXT NOT NULL CHECK (status IN ('pending','approved','rejected')),
    created_at_utc TEXT NOT NULL,
    reviewed_by TEXT,
    reviewed_at_utc TEXT,
    review_note TEXT,
    PRIMARY KEY (venue_id, request_id),
    FOREIGN KEY (venue_id, preference_id, employee_id)
        REFERENCES staff_weekly_availability_preference(venue_id, preference_id, employee_id)
        ON DELETE RESTRICT,
    CHECK (requested_local_start GLOB '[0-2][0-9]:[0-5][0-9]'),
    CHECK (requested_local_end GLOB '[0-2][0-9]:[0-5][0-9]'),
    CHECK (requested_local_start < requested_local_end),
    CHECK ((status = 'pending' AND reviewed_by IS NULL AND reviewed_at_utc IS NULL)
        OR (status IN ('approved','rejected') AND reviewed_by IS NOT NULL AND reviewed_at_utc IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS staff_weekly_availability_correction_event (
    event_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    actor_id TEXT NOT NULL CHECK (length(trim(actor_id)) > 0),
    action TEXT NOT NULL CHECK (action IN ('submitted','approved','rejected')),
    recorded_at_utc TEXT NOT NULL,
    FOREIGN KEY (venue_id, request_id)
        REFERENCES staff_weekly_availability_correction_request(venue_id, request_id)
        ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS staff_availability_correction_employee
    ON staff_weekly_availability_correction_request(venue_id, employee_id, status, created_at_utc);
CREATE TRIGGER IF NOT EXISTS staff_availability_correction_event_no_update
BEFORE UPDATE ON staff_weekly_availability_correction_event
BEGIN SELECT RAISE(ABORT, 'correction event log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS staff_availability_correction_event_no_delete
BEFORE DELETE ON staff_weekly_availability_correction_event
BEGIN SELECT RAISE(ABORT, 'correction event log is append-only'); END;
