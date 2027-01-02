-- Append-only evidence for the single atomic application of an approved offer.
CREATE TABLE IF NOT EXISTS shift_swap_roster_changes (
    event_id TEXT PRIMARY KEY CHECK(length(trim(event_id)) > 0),
    venue_id TEXT NOT NULL,
    offer_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    week_start TEXT NOT NULL,
    revision_before INTEGER NOT NULL CHECK(revision_before >= 0),
    revision_after INTEGER NOT NULL CHECK(revision_after = revision_before + 1),
    applied_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    UNIQUE(venue_id, offer_id),
    FOREIGN KEY(venue_id, offer_id)
        REFERENCES shift_swap_offers(venue_id, offer_id) ON DELETE RESTRICT
);
CREATE TRIGGER IF NOT EXISTS shift_swap_roster_changes_no_update
BEFORE UPDATE ON shift_swap_roster_changes
BEGIN SELECT RAISE(ABORT, 'roster change events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS shift_swap_roster_changes_no_delete
BEFORE DELETE ON shift_swap_roster_changes
BEGIN SELECT RAISE(ABORT, 'roster change events are retained for audit'); END;
