from datetime import datetime, timezone
import pytest
from staff_membership_store import MembershipConflict, MembershipStore
from staff_membership_transition_store import transition_membership

def setup_store(tmp_path):
    store = MembershipStore(tmp_path / "staff.sqlite")
    store.initialize()
    store.create(membership_id="m-1", business_id="biz-a", venue_id="venue-a",
                 staff_identity_id="staff-1", state="pending",
                 occurred_at="2027-01-01T04:00:00+00:00", actor_id="manager-1")
    return store

def transition(store, **overrides):
    args = dict(business_id="biz-a", venue_id="venue-a", membership_id="m-1",
                expected_revision=1, target_state="active", event_id="evt-1",
                actor_id="manager-1", occurred_at=datetime(2027, 1, 1, 5, tzinfo=timezone.utc))
    args.update(overrides)
    return transition_membership(store, **args)

def test_activation_advances_revision_and_appends_event(tmp_path):
    store = setup_store(tmp_path)
    row = transition(store)
    assert (row["state"], row["revision"]) == ("active", 2)
    events = store.list_events(business_id="biz-a", venue_id="venue-a", membership_id="m-1")
    assert [event["to_state"] for event in events] == ["pending", "active"]
    assert events[-1]["actor_id"] == "manager-1"

def test_stale_revision_fails_without_mutating_state_or_history(tmp_path):
    store = setup_store(tmp_path)
    with pytest.raises(MembershipConflict, match="revision conflict"):
        transition(store, expected_revision=2)
    assert store.get(business_id="biz-a", venue_id="venue-a", membership_id="m-1")["revision"] == 1
    assert len(store.list_events(business_id="biz-a", venue_id="venue-a", membership_id="m-1")) == 1

def test_same_event_replay_is_idempotent_while_result_is_current(tmp_path):
    store = setup_store(tmp_path)
    first = transition(store)
    replay = transition(store)
    assert replay == first
    assert len(store.list_events(business_id="biz-a", venue_id="venue-a", membership_id="m-1")) == 2

def test_reused_event_id_for_different_request_is_rejected(tmp_path):
    store = setup_store(tmp_path)
    transition(store)
    with pytest.raises(MembershipConflict, match="event id already used"):
        transition(store, target_state="suspended", expected_revision=2,
                   reason_category="access_review", occurred_at=datetime(2027, 1, 1, 6, tzinfo=timezone.utc))

def test_ended_membership_is_terminal(tmp_path):
    store = setup_store(tmp_path)
    transition(store, target_state="ended", reason_category="contract_ended")
    with pytest.raises(ValueError, match="unsupported membership state transition"):
        transition(store, expected_revision=2, target_state="active", event_id="evt-2",
                   occurred_at=datetime(2027, 1, 1, 6, tzinfo=timezone.utc))

def test_transition_requires_timezone_and_reason_category(tmp_path):
    store = setup_store(tmp_path)
    with pytest.raises(ValueError, match="timezone-aware"):
        transition(store, occurred_at=datetime(2027, 1, 1, 5))
    with pytest.raises(ValueError, match="approved reason"):
        transition(store, target_state="suspended")

def test_cross_venue_or_business_read_cannot_be_transitioned(tmp_path):
    store = setup_store(tmp_path)
    with pytest.raises(MembershipConflict, match="not found"):
        transition(store, venue_id="venue-b")
    with pytest.raises(MembershipConflict, match="not found"):
        transition(store, business_id="biz-b")
