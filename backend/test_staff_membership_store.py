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


def test_membership_event_rejects_mismatched_scope_state_or_revision(tmp_path):
    store = setup_store(tmp_path)
    with store.connect() as conn:
        invalid_events = [
            ("bad-venue", "biz-a", "venue-b", "pending", 1),
            ("bad-business", "biz-b", "venue-a", "pending", 1),
            ("bad-state", "biz-a", "venue-a", "active", 1),
            ("bad-revision", "biz-a", "venue-a", "pending", 2),
        ]
        for event_id, business_id, venue_id, state, revision in invalid_events:
            with pytest.raises(Exception, match="membership event scope or revision mismatch"):
                conn.execute(
                    """INSERT INTO staff_membership_events
                       (event_id,membership_id,business_id,venue_id,from_state,to_state,
                        revision,actor_id,occurred_at,reason_category)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (event_id, "m-1", business_id, venue_id, None, state, revision,
                     "manager-1", "2027-01-01T05:00:00+00:00", "created"),
                )
    assert len(store.list_events(business_id="biz-a", venue_id="venue-a", membership_id="m-1")) == 1


def test_membership_event_guard_allows_matching_transition_revision(tmp_path):
    store = setup_store(tmp_path)
    with store.connect() as conn:
        conn.execute(
            """UPDATE staff_venue_memberships SET state='active',revision=2
               WHERE business_id='biz-a' AND venue_id='venue-a' AND membership_id='m-1'"""
        )
        conn.execute(
            """INSERT INTO staff_membership_events
               (event_id,membership_id,business_id,venue_id,from_state,to_state,
                revision,actor_id,occurred_at,reason_category)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            ("evt-valid", "m-1", "biz-a", "venue-a", "pending", "active", 2,
             "manager-1", "2027-01-01T05:00:00+00:00", None),
        )
    events = store.list_events(business_id="biz-a", venue_id="venue-a", membership_id="m-1")
    assert [event["revision"] for event in events] == [1, 2]
