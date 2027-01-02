import sqlite3
from pathlib import Path

import pytest

from staff_membership_store import SCHEMA as MEMBERSHIP_SCHEMA
from staff_identity_venue_mapping_store import (
    IdentityMappingConflict,
    StaffIdentityVenueMappingStore,
)

NOW = "2027-01-02T00:00:00+00:00"


@pytest.fixture
def setup_db(tmp_path):
    db_path = tmp_path / "staff.sqlite"
    db = sqlite3.connect(db_path)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(MEMBERSHIP_SCHEMA)
    base = Path(__file__).parent
    db.executescript((base / "migrations" / "2026-12-10_staff_identity.sql").read_text())
    db.executescript((base / "migrations" / "2027-01-02_staff_identity_venue_mapping.sql").read_text())
    db.execute("INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
               ("member-a", "venue-a", "Fictional worker", "active", NOW, NOW))
    db.execute("INSERT INTO staff_venue_memberships VALUES (?,?,?,?,?,?,?,?)",
               ("membership-a", "business-a", "venue-a", "identity-a", "active", 1, NOW, NOW))
    db.commit()
    db.close()
    return db_path


def args(**changes):
    values = dict(
        mapping_id="map-a", business_id="business-a", venue_id="venue-a",
        staff_identity_id="identity-a", staff_member_id="member-a",
        actor_id="manager-demo", reason_code="MANAGER_VERIFIED",
        occurred_at_utc=NOW,
    )
    values.update(changes)
    return values


def test_link_and_audit_are_created_atomically(setup_db):
    store = StaffIdentityVenueMappingStore(setup_db)
    row = store.link(**args())
    assert row["staff_identity_id"] == "identity-a"
    with store.connect() as db:
        audit = db.execute(
            "SELECT action,actor_id,reason_code FROM staff_identity_venue_member_map_audit"
        ).fetchone()
    assert tuple(audit) == ("LINKED", "manager-demo", "MANAGER_VERIFIED")


def test_missing_or_cross_venue_targets_are_rejected(setup_db):
    store = StaffIdentityVenueMappingStore(setup_db)
    with pytest.raises(IdentityMappingConflict):
        store.link(**args(venue_id="venue-b"))
    with pytest.raises(IdentityMappingConflict):
        store.link(**args(staff_member_id="unknown"))


def test_duplicate_link_is_rejected_without_second_audit(setup_db):
    store = StaffIdentityVenueMappingStore(setup_db)
    store.link(**args())
    with pytest.raises(IdentityMappingConflict):
        store.link(**args(mapping_id="map-b"))
    with store.connect() as db:
        assert db.execute("SELECT count(*) FROM staff_identity_venue_member_map").fetchone()[0] == 1
        assert db.execute("SELECT count(*) FROM staff_identity_venue_member_map_audit").fetchone()[0] == 1


def test_audit_failure_rolls_back_mapping(setup_db):
    store = StaffIdentityVenueMappingStore(setup_db)
    with store.connect() as db:
        db.execute("""CREATE TRIGGER reject_map_audit
            BEFORE INSERT ON staff_identity_venue_member_map_audit
            BEGIN SELECT RAISE(ABORT,'audit unavailable'); END""")
    with pytest.raises(IdentityMappingConflict):
        store.link(**args())
    with store.connect() as db:
        assert db.execute("SELECT count(*) FROM staff_identity_venue_member_map").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM staff_identity_venue_member_map_audit").fetchone()[0] == 0


def test_requires_timezone_and_explicit_reason(setup_db):
    store = StaffIdentityVenueMappingStore(setup_db)
    with pytest.raises(ValueError):
        store.link(**args(occurred_at_utc="2027-01-02T00:00:00"))
    with pytest.raises(ValueError):
        store.link(**args(reason_code="AUTOMATIC_MATCH"))
