CREATE TABLE IF NOT EXISTS staff_handovers (
    venue_id TEXT NOT NULL, handover_id TEXT NOT NULL, station_id TEXT NOT NULL,
    outgoing_staff_id TEXT NOT NULL, incoming_staff_id TEXT NOT NULL,
    outgoing_shift_id TEXT NOT NULL, incoming_shift_id TEXT NOT NULL,
    pending_task_ids_json TEXT NOT NULL, created_at TEXT NOT NULL,
    created_by_staff_id TEXT NOT NULL, PRIMARY KEY (venue_id, handover_id),
    CHECK(length(trim(venue_id)) > 0), CHECK(length(trim(handover_id)) > 0),
    CHECK(outgoing_staff_id <> incoming_staff_id)
);
CREATE TABLE IF NOT EXISTS staff_handover_acknowledgements (
    event_id TEXT PRIMARY KEY CHECK(length(trim(event_id)) > 0),
    venue_id TEXT NOT NULL, handover_id TEXT NOT NULL,
    incoming_staff_id TEXT NOT NULL, acknowledged_at TEXT NOT NULL,
    UNIQUE(venue_id, handover_id),
    FOREIGN KEY(venue_id, handover_id)
        REFERENCES staff_handovers(venue_id, handover_id) ON DELETE RESTRICT
);
CREATE TRIGGER IF NOT EXISTS staff_handovers_no_update
BEFORE UPDATE ON staff_handovers BEGIN
SELECT RAISE(ABORT, 'staff_handovers is append-only'); END;
CREATE TRIGGER IF NOT EXISTS staff_handovers_no_delete
BEFORE DELETE ON staff_handovers BEGIN
SELECT RAISE(ABORT, 'staff_handovers is retained for audit'); END;
CREATE TRIGGER IF NOT EXISTS staff_handover_acknowledgements_no_update
BEFORE UPDATE ON staff_handover_acknowledgements BEGIN
SELECT RAISE(ABORT, 'staff_handover_acknowledgements is append-only'); END;
CREATE TRIGGER IF NOT EXISTS staff_handover_acknowledgements_no_delete
BEFORE DELETE ON staff_handover_acknowledgements BEGIN
SELECT RAISE(ABORT, 'staff_handover_acknowledgements is retained for audit'); END;
