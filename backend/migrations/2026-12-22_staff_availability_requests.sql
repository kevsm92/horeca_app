-- Employee availability preferences are scheduling inputs, never attendance or leave.
-- Actor/venue authorization and server-derived staff identity are enforced by the service.
PRAGMA foreign_keys = ON;

CREATE TABLE staff_availability_request (
    request_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL CHECK (length(trim(venue_id)) > 0),
    staff_member_id TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('available','unavailable')),
    effective_from TEXT NOT NULL,
    effective_until TEXT NOT NULL,
    weekday INTEGER CHECK (weekday IS NULL OR weekday BETWEEN 1 AND 7),
    local_start TEXT,
    local_end TEXT,
    timezone TEXT NOT NULL CHECK (length(trim(timezone)) > 0),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending','accepted','declined','withdrawn')),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    created_at_utc TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL,
    FOREIGN KEY (staff_member_id, venue_id)
        REFERENCES staff_member(staff_member_id, venue_id) ON DELETE RESTRICT,
    UNIQUE (request_id, venue_id),
    CHECK (effective_from GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    CHECK (effective_until GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    CHECK (effective_from <= effective_until),
    CHECK ((local_start IS NULL AND local_end IS NULL)
        OR (local_start IS NOT NULL AND local_end IS NOT NULL AND local_start < local_end))
);

CREATE INDEX staff_availability_pending_by_venue
    ON staff_availability_request(venue_id, status, effective_from, request_id);
CREATE INDEX staff_availability_by_employee
    ON staff_availability_request(venue_id, staff_member_id, created_at_utc, request_id);

CREATE TRIGGER staff_availability_revision_guard
BEFORE UPDATE ON staff_availability_request
WHEN NEW.revision != OLD.revision + 1
  OR OLD.status != 'pending'
  OR NEW.status NOT IN ('accepted','declined','withdrawn')
  OR NEW.request_id != OLD.request_id
  OR NEW.venue_id != OLD.venue_id
  OR NEW.staff_member_id != OLD.staff_member_id
  OR NEW.kind != OLD.kind
  OR NEW.effective_from != OLD.effective_from
  OR NEW.effective_until != OLD.effective_until
  OR NEW.weekday IS NOT OLD.weekday
  OR NEW.local_start IS NOT OLD.local_start
  OR NEW.local_end IS NOT OLD.local_end
  OR NEW.timezone != OLD.timezone
  OR NEW.created_at_utc != OLD.created_at_utc
BEGIN
    SELECT RAISE(ABORT, 'availability request transition or revision invalid');
END;

CREATE TABLE staff_availability_audit (
    event_id TEXT PRIMARY KEY,
    request_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    actor_id TEXT NOT NULL CHECK (length(trim(actor_id)) > 0),
    action TEXT NOT NULL CHECK (action IN ('submitted','accepted','declined','withdrawn')),
    from_status TEXT CHECK (from_status IS NULL OR from_status = 'pending'),
    to_status TEXT NOT NULL CHECK (to_status IN ('pending','accepted','declined','withdrawn')),
    request_revision INTEGER NOT NULL CHECK (request_revision >= 1),
    occurred_at_utc TEXT NOT NULL,
    FOREIGN KEY (request_id, venue_id)
        REFERENCES staff_availability_request(request_id, venue_id) ON DELETE RESTRICT,
    CHECK (
        (action = 'submitted' AND from_status IS NULL AND to_status = 'pending' AND request_revision = 1)
        OR
        (action IN ('accepted','declined','withdrawn') AND from_status = 'pending'
            AND to_status = action AND request_revision > 1)
    )
);
CREATE INDEX staff_availability_audit_timeline
    ON staff_availability_audit(venue_id, request_id, occurred_at_utc, event_id);
CREATE TRIGGER staff_availability_audit_no_update
BEFORE UPDATE ON staff_availability_audit
BEGIN SELECT RAISE(ABORT, 'availability audit is append-only'); END;
CREATE TRIGGER staff_availability_audit_no_delete
BEFORE DELETE ON staff_availability_audit
BEGIN SELECT RAISE(ABORT, 'availability audit is append-only'); END;
