-- HORECA kiosk registry schema slice (SQLite; design migration, not wired to runtime).
-- Apply only inside an authenticated, venue-authorized transaction.
-- Store a verifier for a random high-entropy secret, never the secret itself.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS kiosk_devices (
    device_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL CHECK(length(trim(venue_id)) > 0),
    purpose TEXT NOT NULL CHECK(purpose = 'attendance_kiosk'),
    label TEXT NOT NULL CHECK(length(trim(label)) BETWEEN 1 AND 80),
    state TEXT NOT NULL CHECK(state IN ('PENDING_ACTIVATION','ACTIVE','REVOKED')),
    credential_verifier TEXT,
    credential_version INTEGER NOT NULL DEFAULT 0 CHECK(credential_version >= 0),
    created_at_utc TEXT NOT NULL,
    created_by TEXT NOT NULL,
    activated_at_utc TEXT,
    rotated_at_utc TEXT,
    revoked_at_utc TEXT,
    revoked_by TEXT,
    CHECK (
      (state = 'PENDING_ACTIVATION' AND credential_verifier IS NULL
       AND activated_at_utc IS NULL AND revoked_at_utc IS NULL)
      OR
      (state = 'ACTIVE' AND credential_verifier IS NOT NULL
       AND credential_version >= 1 AND activated_at_utc IS NOT NULL
       AND revoked_at_utc IS NULL AND revoked_by IS NULL)
      OR
      (state = 'REVOKED' AND credential_verifier IS NULL
       AND revoked_at_utc IS NOT NULL AND revoked_by IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_kiosk_devices_venue_state
ON kiosk_devices(venue_id, state);

CREATE TABLE IF NOT EXISTS kiosk_activation_challenges (
    challenge_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL REFERENCES kiosk_devices(device_id),
    challenge_hash TEXT NOT NULL UNIQUE,
    created_at_utc TEXT NOT NULL,
    expires_at_utc TEXT NOT NULL,
    consumed_at_utc TEXT,
    CHECK(expires_at_utc > created_at_utc),
    CHECK(consumed_at_utc IS NULL OR consumed_at_utc >= created_at_utc)
);

CREATE INDEX IF NOT EXISTS idx_kiosk_challenges_device
ON kiosk_activation_challenges(device_id, expires_at_utc);

CREATE TABLE IF NOT EXISTS kiosk_device_audit (
    audit_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL,
    device_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK(action IN (
      'ENROLL_REQUESTED','ACTIVATED','CREDENTIAL_ROTATED','REVOKED','ACTIVATION_FAILED'
    )),
    occurred_at_utc TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK(outcome IN ('SUCCESS','DENIED','FAILED')),
    reason_code TEXT NOT NULL CHECK(length(reason_code) <= 64)
);

CREATE INDEX IF NOT EXISTS idx_kiosk_device_audit_venue_time
ON kiosk_device_audit(venue_id, occurred_at_utc);

-- Registry identity is server-owned; moving a device between venues requires
-- revocation and a fresh enrollment, never an UPDATE of venue_id.
CREATE TRIGGER IF NOT EXISTS kiosk_device_identity_immutable
BEFORE UPDATE OF device_id, venue_id, purpose, created_at_utc, created_by
ON kiosk_devices
BEGIN SELECT RAISE(ABORT, 'kiosk device identity is immutable'); END;

CREATE TRIGGER IF NOT EXISTS kiosk_device_state_transition_guard
BEFORE UPDATE OF state ON kiosk_devices
WHEN NOT (
  (OLD.state = 'PENDING_ACTIVATION' AND NEW.state IN ('ACTIVE','REVOKED'))
  OR (OLD.state = 'ACTIVE' AND NEW.state = 'REVOKED')
)
BEGIN SELECT RAISE(ABORT, 'invalid kiosk device state transition'); END;

CREATE TRIGGER IF NOT EXISTS kiosk_challenge_identity_immutable
BEFORE UPDATE OF challenge_id, device_id, challenge_hash, created_at_utc, expires_at_utc
ON kiosk_activation_challenges
BEGIN SELECT RAISE(ABORT, 'activation challenge identity is immutable'); END;

CREATE TRIGGER IF NOT EXISTS kiosk_challenge_no_reopen
BEFORE UPDATE OF consumed_at_utc ON kiosk_activation_challenges
WHEN OLD.consumed_at_utc IS NOT NULL AND NEW.consumed_at_utc IS NULL
BEGIN SELECT RAISE(ABORT, 'consumed activation challenge cannot be reopened'); END;

CREATE TRIGGER IF NOT EXISTS kiosk_device_audit_no_update
BEFORE UPDATE ON kiosk_device_audit
BEGIN SELECT RAISE(ABORT, 'kiosk device audit is append-only'); END;

CREATE TRIGGER IF NOT EXISTS kiosk_device_audit_no_delete
BEFORE DELETE ON kiosk_device_audit
BEGIN SELECT RAISE(ABORT, 'kiosk device audit is append-only'); END;
