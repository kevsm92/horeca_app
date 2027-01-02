-- One manager decision per accepted offer; append-only evidence.
CREATE TABLE IF NOT EXISTS shift_swap_manager_reviews (
    event_id TEXT PRIMARY KEY CHECK(length(trim(event_id)) > 0),
    venue_id TEXT NOT NULL,
    offer_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    decision TEXT NOT NULL CHECK(decision IN ('approve', 'reject')),
    reviewed_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    UNIQUE(venue_id, offer_id),
    FOREIGN KEY(venue_id, offer_id)
        REFERENCES shift_swap_offers(venue_id, offer_id) ON DELETE RESTRICT
);
CREATE TRIGGER IF NOT EXISTS shift_swap_manager_reviews_no_update
BEFORE UPDATE ON shift_swap_manager_reviews
BEGIN SELECT RAISE(ABORT, 'manager review events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS shift_swap_manager_reviews_no_delete
BEFORE DELETE ON shift_swap_manager_reviews
BEGIN SELECT RAISE(ABORT, 'manager review events are retained for audit'); END;
