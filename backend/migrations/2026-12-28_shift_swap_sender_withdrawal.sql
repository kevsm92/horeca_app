-- Separate append-only sender-withdrawal ledger; preserves the existing
-- recipient-retraction event CHECK constraint and canonical offer key.
CREATE TABLE IF NOT EXISTS shift_swap_sender_withdrawals (
    event_id TEXT PRIMARY KEY CHECK(length(trim(event_id)) > 0),
    venue_id TEXT NOT NULL,
    offer_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    withdrawn_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    UNIQUE(venue_id, offer_id),
    FOREIGN KEY(venue_id, offer_id)
        REFERENCES shift_swap_offers(venue_id, offer_id) ON DELETE RESTRICT
);
CREATE TRIGGER IF NOT EXISTS shift_swap_sender_withdrawals_no_update
BEFORE UPDATE ON shift_swap_sender_withdrawals
BEGIN SELECT RAISE(ABORT, 'sender withdrawal events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS shift_swap_sender_withdrawals_no_delete
BEFORE DELETE ON shift_swap_sender_withdrawals
BEGIN SELECT RAISE(ABORT, 'sender withdrawal events are retained for audit'); END;
