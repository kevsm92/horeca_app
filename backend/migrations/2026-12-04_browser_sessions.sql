-- SQLite session persistence foundation (design migration; not wired to HTTP).
-- Store SHA-256 digests of high-entropy opaque tokens, never browser tokens.
-- All timestamps are UTC Unix seconds. Application code must enforce idle AND
-- absolute expiry on every request and atomically rotate/revoke sessions.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS browser_sessions (
  session_digest TEXT PRIMARY KEY
    CHECK(length(session_digest) = 64 AND session_digest NOT GLOB '*[^0-9a-f]*'),
  principal_id TEXT NOT NULL CHECK(length(principal_id) BETWEEN 1 AND 128),
  venue_id TEXT NOT NULL CHECK(length(venue_id) BETWEEN 1 AND 128),
  csrf_digest TEXT NOT NULL
    CHECK(length(csrf_digest) = 64 AND csrf_digest NOT GLOB '*[^0-9a-f]*'),
  issued_at INTEGER NOT NULL CHECK(issued_at >= 0),
  idle_expires_at INTEGER NOT NULL,
  absolute_expires_at INTEGER NOT NULL,
  revoked_at INTEGER,
  CHECK(idle_expires_at > issued_at),
  CHECK(absolute_expires_at >= idle_expires_at),
  CHECK(revoked_at IS NULL OR revoked_at >= issued_at)
);

CREATE INDEX IF NOT EXISTS browser_sessions_principal_venue
  ON browser_sessions(principal_id, venue_id);
CREATE INDEX IF NOT EXISTS browser_sessions_expiry
  ON browser_sessions(idle_expires_at, absolute_expires_at)
  WHERE revoked_at IS NULL;

-- No token, CSRF value, credential, or request payload is stored in this log.
CREATE TABLE IF NOT EXISTS browser_session_events (
  event_id INTEGER PRIMARY KEY,
  session_digest TEXT NOT NULL
    CHECK(length(session_digest) = 64 AND session_digest NOT GLOB '*[^0-9a-f]*'),
  event_type TEXT NOT NULL
    CHECK(event_type IN ('created', 'rotated', 'revoked', 'expired')),
  occurred_at INTEGER NOT NULL CHECK(occurred_at >= 0),
  actor_principal_id TEXT,
  reason_code TEXT NOT NULL CHECK(length(reason_code) BETWEEN 1 AND 64)
);

CREATE INDEX IF NOT EXISTS browser_session_events_digest
  ON browser_session_events(session_digest, occurred_at);

CREATE TRIGGER IF NOT EXISTS browser_session_events_no_update
BEFORE UPDATE ON browser_session_events BEGIN
  SELECT RAISE(ABORT, 'session events are append-only');
END;
CREATE TRIGGER IF NOT EXISTS browser_session_events_no_delete
BEFORE DELETE ON browser_session_events BEGIN
  SELECT RAISE(ABORT, 'session events are append-only');
END;
