-- Venue-scoped staff identity foundation. Apply once; no real identities or credentials.
PRAGMA foreign_keys = ON;

CREATE TABLE staff_member (
    staff_member_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL CHECK (length(trim(venue_id)) > 0),
    display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0),
    employment_state TEXT NOT NULL CHECK (employment_state IN ('onboarding','active','suspended','offboarded')),
    created_at_utc TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL,
    UNIQUE (staff_member_id, venue_id)
);

CREATE TABLE staff_login (
    staff_login_id TEXT PRIMARY KEY,
    staff_member_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    normalized_login TEXT NOT NULL CHECK (length(trim(normalized_login)) > 0),
    password_hash TEXT NOT NULL CHECK (length(password_hash) >= 20),
    credential_version INTEGER NOT NULL DEFAULT 1 CHECK (credential_version > 0),
    disabled_at_utc TEXT,
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (staff_member_id, venue_id)
        REFERENCES staff_member(staff_member_id, venue_id) ON DELETE RESTRICT,
    UNIQUE (venue_id, normalized_login)
);

CREATE TABLE staff_role_grant (
    staff_role_grant_id TEXT PRIMARY KEY,
    staff_member_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('staff','shift_lead','manager','owner','hr_manager')),
    granted_by_actor_id TEXT NOT NULL CHECK (length(trim(granted_by_actor_id)) > 0),
    granted_at_utc TEXT NOT NULL,
    revoked_at_utc TEXT,
    reason_code TEXT,
    FOREIGN KEY (staff_member_id, venue_id)
        REFERENCES staff_member(staff_member_id, venue_id) ON DELETE RESTRICT,
    CHECK (revoked_at_utc IS NULL OR revoked_at_utc >= granted_at_utc)
);
CREATE UNIQUE INDEX one_active_staff_role
    ON staff_role_grant(staff_member_id, venue_id, role)
    WHERE revoked_at_utc IS NULL;

CREATE TABLE staff_audit_event (
    event_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL CHECK (length(trim(venue_id)) > 0),
    actor_id TEXT NOT NULL CHECK (length(trim(actor_id)) > 0),
    subject_staff_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('onboarded','login_enabled','role_granted','role_revoked','login_disabled','offboarded')),
    occurred_at_utc TEXT NOT NULL,
    request_id TEXT NOT NULL CHECK (length(trim(request_id)) > 0),
    metadata_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (subject_staff_id, venue_id)
        REFERENCES staff_member(staff_member_id, venue_id) ON DELETE RESTRICT
);
CREATE INDEX staff_audit_by_venue_time
    ON staff_audit_event(venue_id, occurred_at_utc, event_id);

CREATE TRIGGER staff_audit_no_update
BEFORE UPDATE ON staff_audit_event
BEGIN
    SELECT RAISE(ABORT, 'staff audit events are append-only');
END;
CREATE TRIGGER staff_audit_no_delete
BEFORE DELETE ON staff_audit_event
BEGIN
    SELECT RAISE(ABORT, 'staff audit events are append-only');
END;
