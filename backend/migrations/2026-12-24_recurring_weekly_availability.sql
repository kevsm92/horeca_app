-- Durable employee-declared recurring weekly preferences; advisory only.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS staff_weekly_availability_preference (
    venue_id TEXT NOT NULL,
    preference_id TEXT NOT NULL,
    employee_id TEXT NOT NULL,
    weekday INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),
    local_start TEXT NOT NULL,
    local_end TEXT NOT NULL,
    timezone_name TEXT NOT NULL CHECK (length(trim(timezone_name)) > 0),
    starts_on TEXT NOT NULL,
    ends_on TEXT,
    label TEXT NOT NULL CHECK (length(label) <= 80),
    status TEXT NOT NULL CHECK (status IN ('active','revoked')),
    revision INTEGER NOT NULL CHECK (revision >= 1),
    created_at_utc TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL,
    PRIMARY KEY (venue_id, preference_id),
    UNIQUE (venue_id, preference_id, employee_id),
    FOREIGN KEY (employee_id, venue_id)
        REFERENCES staff_member(staff_member_id, venue_id) ON DELETE RESTRICT,
    CHECK (local_start GLOB '[0-2][0-9]:[0-5][0-9]'),
    CHECK (local_end GLOB '[0-2][0-9]:[0-5][0-9]'),
    CHECK (local_start < local_end),
    CHECK (starts_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    CHECK (ends_on IS NULL OR (ends_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND ends_on >= starts_on))
);
CREATE INDEX IF NOT EXISTS staff_weekly_preference_employee
    ON staff_weekly_availability_preference(venue_id, employee_id, status, weekday);

CREATE TABLE IF NOT EXISTS staff_weekly_availability_audit (
    event_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL,
    preference_id TEXT NOT NULL,
    employee_id TEXT NOT NULL,
    actor_id TEXT NOT NULL CHECK (length(trim(actor_id)) > 0),
    action TEXT NOT NULL CHECK (action IN ('created','revised','revoked')),
    previous_revision INTEGER,
    revision INTEGER NOT NULL CHECK (revision >= 1),
    recorded_at_utc TEXT NOT NULL,
    FOREIGN KEY (venue_id, preference_id, employee_id)
        REFERENCES staff_weekly_availability_preference(venue_id, preference_id, employee_id) ON DELETE RESTRICT,
    CHECK ((action = 'created' AND previous_revision IS NULL AND revision = 1)
        OR (action IN ('revised','revoked') AND previous_revision >= 1 AND revision = previous_revision + 1))
);
CREATE INDEX IF NOT EXISTS staff_weekly_availability_audit_timeline
    ON staff_weekly_availability_audit(venue_id, preference_id, recorded_at_utc, event_id);
CREATE TRIGGER IF NOT EXISTS staff_weekly_availability_audit_no_update
BEFORE UPDATE ON staff_weekly_availability_audit
BEGIN SELECT RAISE(ABORT, 'weekly availability audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS staff_weekly_availability_audit_no_delete
BEFORE DELETE ON staff_weekly_availability_audit
BEGIN SELECT RAISE(ABORT, 'weekly availability audit is append-only'); END;
