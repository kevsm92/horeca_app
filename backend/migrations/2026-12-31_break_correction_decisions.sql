-- Durable schema for the manager decision ledger.
-- Apply after the break_correction_requests table exists.
CREATE TABLE IF NOT EXISTS break_correction_decisions (
    venue_id TEXT NOT NULL CHECK(length(trim(venue_id)) > 0),
    request_id TEXT NOT NULL CHECK(length(trim(request_id)) > 0),
    revision INTEGER NOT NULL CHECK(revision >= 2),
    actor_id TEXT NOT NULL CHECK(length(trim(actor_id)) > 0),
    action TEXT NOT NULL CHECK(action IN ('APPROVED', 'REJECTED')),
    decided_at TEXT NOT NULL CHECK(length(trim(decided_at)) > 0),
    note TEXT NOT NULL CHECK(length(trim(note)) BETWEEN 1 AND 240),
    event_id TEXT NOT NULL UNIQUE CHECK(length(trim(event_id)) > 0),
    payload TEXT NOT NULL CHECK(length(trim(payload)) > 0),
    PRIMARY KEY (venue_id, request_id, revision),
    FOREIGN KEY (venue_id, request_id)
        REFERENCES break_correction_requests(venue_id, request_id)
        ON DELETE RESTRICT
);

CREATE TRIGGER IF NOT EXISTS break_correction_decisions_no_update
BEFORE UPDATE ON break_correction_decisions BEGIN
    SELECT RAISE(ABORT, 'break correction decisions are append-only');
END;

CREATE TRIGGER IF NOT EXISTS break_correction_decisions_no_delete
BEFORE DELETE ON break_correction_decisions BEGIN
    SELECT RAISE(ABORT, 'break correction decisions are retained');
END;
