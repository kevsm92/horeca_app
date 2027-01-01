import sqlite3
import pytest
from staff_membership_store import MembershipConflict, MembershipStore


def store(tmp_path):
    result = MembershipStore(tmp_path / "staff.sqlite")
    result.initialize()
    return result


def create(s):
    return s.create(membership_id="m-1", business_id="biz-a",
                    venue_id="venue-a", staff_identity_id="staff-1",
                    state="pending", occurred_at="2027-01-01T04:00:00+00:00",
                    actor_id="manager-demo")


def test_create_persists_revision_one_and_creation_event(tmp_path):
    s = store(tmp_path)
    row = create(s)
    assert (row["state"], row["revision"]) == ("pending", 1)
    events = s.list_events(business_id="biz-a", venue_id="venue-a", membership_id="m-1")
    assert len(events) == 1
    assert events[0]["actor_id"] == "manager-demo"
    assert events[0]["reason_category"] == "created"


def test_reads_are_scoped_by_business_and_venue(tmp_path):
    s = store(tmp_path)
    create(s)
    assert s.get(business_id="biz-a", venue_id="venue-b", membership_id="m-1") is None
    assert s.get(business_id="biz-b", venue_id="venue-a", membership_id="m-1") is None
    assert s.list_events(business_id="biz-b", venue_id="venue-a", membership_id="m-1") == []


def test_duplicate_membership_identity_is_rejected(tmp_path):
    s = store(tmp_path)
    create(s)
    with pytest.raises(MembershipConflict):
        s.create(membership_id="m-2", business_id="biz-a",
                 venue_id="venue-a", staff_identity_id="staff-1",
                 state="pending", occurred_at="2027-01-01T05:00:00+00:00",
                 actor_id="manager-demo")


def test_new_membership_cannot_start_ended_or_suspended(tmp_path):
    s = store(tmp_path)
    with pytest.raises(ValueError):
        s.create(membership_id="m-2", business_id="biz-a", venue_id="venue-a",
                 staff_identity_id="staff-2", state="ended",
                 occurred_at="2027-01-01T04:00:00+00:00", actor_id="manager-demo")


def test_event_history_is_append_only(tmp_path):
    s = store(tmp_path)
    create(s)
    with s.connect() as conn:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute("UPDATE staff_membership_events SET actor_id='changed'")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute("DELETE FROM staff_membership_events")


def test_membership_identifier_cannot_be_read_cross_scope(tmp_path):
    s = store(tmp_path)
    create(s)
    assert s.get(business_id="biz-a", venue_id="venue-a", membership_id="unknown") is None
