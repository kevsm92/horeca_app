-- Versioned, venue-scoped policy configuration. Apply after the workforce
-- identity foundation. This stores provenance; it does not encode legal limits.
PRAGMA foreign_keys = ON;

CREATE TABLE workforce_policy_profile (
    policy_id TEXT NOT NULL CHECK(length(trim(policy_id))>0),
    version INTEGER NOT NULL CHECK(version>=1),
    business_id TEXT NOT NULL CHECK(length(trim(business_id))>0),
    venue_id TEXT NOT NULL CHECK(length(trim(venue_id))>0),
    effective_from TEXT NOT NULL CHECK(effective_from GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    effective_until TEXT CHECK(effective_until IS NULL OR (effective_until GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND effective_until>=effective_from)),
    status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','approved','withdrawn')),
    reviewer_id TEXT,
    approved_at_utc TEXT,
    PRIMARY KEY(policy_id,version),
    UNIQUE(business_id,venue_id,policy_id,version),
    CHECK((status='draft' AND reviewer_id IS NULL AND approved_at_utc IS NULL)
       OR (status IN ('approved','withdrawn') AND length(trim(reviewer_id))>0 AND length(trim(approved_at_utc))>0))
);
CREATE INDEX workforce_policy_scope_date ON workforce_policy_profile
    (business_id,venue_id,status,effective_from,effective_until);

CREATE TABLE workforce_policy_category (
    policy_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    worker_category TEXT NOT NULL CHECK(length(trim(worker_category))>0),
    PRIMARY KEY(policy_id,version,worker_category),
    FOREIGN KEY(policy_id,version) REFERENCES workforce_policy_profile(policy_id,version) ON DELETE RESTRICT
);
CREATE TABLE workforce_policy_source (
    policy_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    source_id TEXT NOT NULL CHECK(length(trim(source_id))>0),
    PRIMARY KEY(policy_id,version,source_id),
    FOREIGN KEY(policy_id,version) REFERENCES workforce_policy_profile(policy_id,version) ON DELETE RESTRICT
);
CREATE TABLE workforce_policy_approval_event (
    event_id TEXT PRIMARY KEY CHECK(length(trim(event_id))>0),
    business_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    policy_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    reviewer_id TEXT NOT NULL CHECK(length(trim(reviewer_id))>0),
    approved_at_utc TEXT NOT NULL,
    FOREIGN KEY(business_id,venue_id,policy_id,version)
      REFERENCES workforce_policy_profile(business_id,venue_id,policy_id,version) ON DELETE RESTRICT
);
CREATE TRIGGER workforce_policy_approval_guard BEFORE INSERT ON workforce_policy_approval_event
WHEN NOT EXISTS (SELECT 1 FROM workforce_policy_profile p
 WHERE p.business_id=NEW.business_id AND p.venue_id=NEW.venue_id
 AND p.policy_id=NEW.policy_id AND p.version=NEW.version
 AND p.status='approved' AND EXISTS (SELECT 1 FROM workforce_policy_category c WHERE c.policy_id=p.policy_id AND c.version=p.version)
 AND EXISTS (SELECT 1 FROM workforce_policy_source s WHERE s.policy_id=p.policy_id AND s.version=p.version)
 AND p.reviewer_id=NEW.reviewer_id AND p.approved_at_utc=NEW.approved_at_utc)
BEGIN SELECT RAISE(ABORT,'policy approval provenance mismatch'); END;
CREATE TRIGGER workforce_policy_profile_transition_guard BEFORE UPDATE ON workforce_policy_profile
WHEN OLD.status!='draft' OR NEW.status NOT IN ('approved','withdrawn')
 OR NEW.policy_id!=OLD.policy_id OR NEW.version!=OLD.version
 OR NEW.business_id!=OLD.business_id OR NEW.venue_id!=OLD.venue_id
 OR NEW.effective_from!=OLD.effective_from OR NEW.effective_until IS NOT OLD.effective_until
 OR NEW.status!='approved' OR length(trim(NEW.reviewer_id))=0
 OR length(trim(NEW.approved_at_utc))=0
BEGIN SELECT RAISE(ABORT,'policy profile is immutable after approval'); END;
CREATE TRIGGER workforce_policy_category_insert_guard BEFORE INSERT ON workforce_policy_category
WHEN NOT EXISTS (SELECT 1 FROM workforce_policy_profile p WHERE p.policy_id=NEW.policy_id AND p.version=NEW.version AND p.status='draft')
BEGIN SELECT RAISE(ABORT,'policy profile categories may only be added to drafts'); END;
CREATE TRIGGER workforce_policy_source_insert_guard BEFORE INSERT ON workforce_policy_source
WHEN NOT EXISTS (SELECT 1 FROM workforce_policy_profile p WHERE p.policy_id=NEW.policy_id AND p.version=NEW.version AND p.status='draft')
BEGIN SELECT RAISE(ABORT,'policy profile sources may only be added to drafts'); END;
CREATE TRIGGER workforce_policy_category_no_update BEFORE UPDATE ON workforce_policy_category
BEGIN SELECT RAISE(ABORT,'policy profile categories are immutable'); END;
CREATE TRIGGER workforce_policy_category_no_delete BEFORE DELETE ON workforce_policy_category
BEGIN SELECT RAISE(ABORT,'policy profile categories are immutable'); END;
CREATE TRIGGER workforce_policy_source_no_update BEFORE UPDATE ON workforce_policy_source
BEGIN SELECT RAISE(ABORT,'policy profile sources are immutable'); END;
CREATE TRIGGER workforce_policy_source_no_delete BEFORE DELETE ON workforce_policy_source
BEGIN SELECT RAISE(ABORT,'policy profile sources are immutable'); END;
CREATE TRIGGER workforce_policy_approval_no_update BEFORE UPDATE ON workforce_policy_approval_event
BEGIN SELECT RAISE(ABORT,'policy approval events are append-only'); END;
CREATE TRIGGER workforce_policy_approval_no_delete BEFORE DELETE ON workforce_policy_approval_event
BEGIN SELECT RAISE(ABORT,'policy approval events are append-only'); END;
