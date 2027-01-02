-- Single-use staff invitation persistence. Raw tokens are never stored.
-- Apply after 2026-12-10_staff_identity.sql. All timestamps are server-generated UTC.
PRAGMA foreign_keys = ON;

CREATE TABLE staff_invitation (
    invitation_id TEXT PRIMARY KEY,
    staff_member_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    token_digest TEXT NOT NULL UNIQUE
        CHECK (length(token_digest) = 64 AND token_digest NOT GLOB '*[^0-9a-f]*'),
    issued_by_actor_id TEXT NOT NULL CHECK (length(trim(issued_by_actor_id)) > 0),
    issued_at_utc TEXT NOT NULL,
    expires_at_utc TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending','consumed','revoked','expired')),
    consumed_at_utc TEXT,
    revoked_at_utc TEXT,
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision > 0),
    FOREIGN KEY (staff_member_id, venue_id)
        REFERENCES staff_member(staff_member_id, venue_id) ON DELETE RESTRICT,
    CHECK (expires_at_utc > issued_at_utc),
    CHECK (
        (status = 'pending' AND consumed_at_utc IS NULL AND revoked_at_utc IS NULL)
        OR (status = 'consumed' AND consumed_at_utc IS NOT NULL AND revoked_at_utc IS NULL)
        OR (status = 'revoked' AND consumed_at_utc IS NULL AND revoked_at_utc IS NOT NULL)
        OR (status = 'expired' AND consumed_at_utc IS NULL AND revoked_at_utc IS NULL)
    )
);
CREATE UNIQUE INDEX one_pending_invitation_per_membership
    ON staff_invitation(staff_member_id, venue_id) WHERE status = 'pending';
CREATE INDEX staff_invitation_digest_lookup
    ON staff_invitation(token_digest);

CREATE TABLE staff_invitation_audit (
    event_id TEXT PRIMARY KEY,
    invitation_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    actor_id TEXT NOT NULL CHECK (length(trim(actor_id)) > 0),
    action TEXT NOT NULL CHECK (action IN ('issued','consumed','revoked','expired','reissued')),
    occurred_at_utc TEXT NOT NULL,
    request_id TEXT NOT NULL CHECK (length(trim(request_id)) > 0),
    FOREIGN KEY (invitation_id) REFERENCES staff_invitation(invitation_id) ON DELETE RESTRICT
);
CREATE INDEX staff_invitation_audit_venue_time
    ON staff_invitation_audit(venue_id, occurred_at_utc, event_id);
CREATE TRIGGER staff_invitation_audit_no_update
BEFORE UPDATE ON staff_invitation_audit
BEGIN SELECT RAISE(ABORT, 'invitation audit is append-only'); END;
CREATE TRIGGER staff_invitation_audit_no_delete
BEFORE DELETE ON staff_invitation_audit
BEGIN SELECT RAISE(ABORT, 'invitation audit is append-only'); END;

CREATE TRIGGER staff_invitation_terminal_state
BEFORE UPDATE ON staff_invitation
WHEN OLD.status <> 'pending'
  OR NEW.status NOT IN ('consumed','revoked','expired')
  OR NEW.invitation_id <> OLD.invitation_id
  OR NEW.staff_member_id <> OLD.staff_member_id
  OR NEW.venue_id <> OLD.venue_id
  OR NEW.token_digest <> OLD.token_digest
  OR NEW.issued_by_actor_id <> OLD.issued_by_actor_id
  OR NEW.issued_at_utc <> OLD.issued_at_utc
  OR NEW.expires_at_utc <> OLD.expires_at_utc
  OR NEW.revision <> OLD.revision + 1
BEGIN SELECT RAISE(ABORT, 'invalid or terminal invitation transition'); END;
