-- Staff employment lifecycle guards v1.
-- Apply after docs/architecture/staff-identity-schema-v1.md schema.
-- Run inside the repository migration transaction with PRAGMA foreign_keys=ON.

-- A person may have at most one non-offboarded employment episode per venue.
-- A rehire is represented by a new episode only after the previous episode
-- reaches OFFBOARDED. The same staff identity may exist in another venue.
CREATE UNIQUE INDEX uq_staff_one_open_episode
ON staff_employment_episodes (business_id, venue_id, staff_id)
WHERE lifecycle_state <> 'OFFBOARDED';

-- Explicit lifecycle graph:
-- INVITED -> ACTIVE | SUSPENDED | OFFBOARDED
-- ACTIVE -> SUSPENDED | OFFBOARDED
-- SUSPENDED -> ACTIVE | OFFBOARDED
-- OFFBOARDED is terminal; rehire creates a new episode.
CREATE TRIGGER trg_staff_episode_transition_guard
BEFORE UPDATE OF lifecycle_state, ended_at_utc
ON staff_employment_episodes
FOR EACH ROW
BEGIN
  SELECT CASE
    WHEN NEW.lifecycle_state <> OLD.lifecycle_state
     AND NOT (
       (OLD.lifecycle_state = 'INVITED' AND NEW.lifecycle_state IN ('ACTIVE','SUSPENDED','OFFBOARDED'))
       OR (OLD.lifecycle_state = 'ACTIVE' AND NEW.lifecycle_state IN ('SUSPENDED','OFFBOARDED'))
       OR (OLD.lifecycle_state = 'SUSPENDED' AND NEW.lifecycle_state IN ('ACTIVE','OFFBOARDED'))
     )
    THEN RAISE(ABORT, 'invalid staff lifecycle transition')
  END;

  SELECT CASE
    WHEN NEW.lifecycle_state = 'OFFBOARDED' AND NEW.ended_at_utc IS NULL
    THEN RAISE(ABORT, 'offboarding requires ended_at_utc')
  END;

  SELECT CASE
    WHEN NEW.lifecycle_state <> 'OFFBOARDED' AND NEW.ended_at_utc IS NOT NULL
    THEN RAISE(ABORT, 'only offboarded episodes may have ended_at_utc')
  END;
END;

-- Important: these database guards do not implement authorization, session
-- revocation, capability grant revocation, or atomic audit-event insertion.
-- The application service must perform those actions in the same transaction.
-- Do not apply to production until the actual migration runner is identified,
-- transaction behavior is verified, and integration tests cover audit rollback.
