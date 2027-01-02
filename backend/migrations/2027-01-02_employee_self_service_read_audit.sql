-- Minimal audit provenance for successful employee self-service reads.
-- No response contents, IPs, credentials, health or payroll values are stored.
PRAGMA foreign_keys = ON;

CREATE TABLE employee_self_service_read_audit (
    event_id TEXT PRIMARY KEY CHECK(length(trim(event_id)) > 0),
    venue_id TEXT NOT NULL CHECK(length(trim(venue_id)) > 0),
    actor_staff_id TEXT NOT NULL CHECK(length(trim(actor_staff_id)) > 0),
    subject_staff_id TEXT NOT NULL CHECK(length(trim(subject_staff_id)) > 0),
    record_scope TEXT NOT NULL CHECK(record_scope = 'own_records'),
    outcome TEXT NOT NULL CHECK(outcome = 'allowed'),
    occurred_at_utc TEXT NOT NULL,
    request_id TEXT NOT NULL CHECK(length(trim(request_id)) > 0),
    policy_version TEXT NOT NULL CHECK(length(trim(policy_version)) > 0),
    CHECK(actor_staff_id = subject_staff_id),
    UNIQUE(venue_id, actor_staff_id, request_id)
);

CREATE INDEX employee_self_service_read_audit_scope
    ON employee_self_service_read_audit(venue_id, occurred_at_utc, event_id);

CREATE TRIGGER employee_self_service_read_audit_no_update
BEFORE UPDATE ON employee_self_service_read_audit
BEGIN SELECT RAISE(ABORT, 'self-service audit events are append-only'); END;

CREATE TRIGGER employee_self_service_read_audit_no_delete
BEFORE DELETE ON employee_self_service_read_audit
BEGIN SELECT RAISE(ABORT, 'self-service audit events are append-only'); END;
