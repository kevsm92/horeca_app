from datetime import datetime, timezone

import pytest

from staff_membership_event_page import list_membership_event_page
from staff_membership_store import MembershipStore
from staff_membership_transition_store import transition_membership


def setup_store(tmp_path):
    store = MembershipStore(tmp_path / "staff.sqlite")
    store.initialize()
    store.create(
        membership_id="membership-a", business_id="business-a", venue_id="venue-a",
        staff_identity_id="staff-a", state="pending",
        occurred_at="2027-01-01T08:00:00+00:00", actor_id="manager-a",
    )
    transition_membership(
        store, business_id="business-a", venue_id="venue-a",
        membership_id="membership-a", expected_revision=1, target_state="active",
        event_id="event-active", actor_id="manager-a",
        occurred_at=datetime(2027, 1, 1, 9, tzinfo=timezone.utc),
    )
    transition_membership(
        store, business_id="business-a", venue_id="venue-a",
        membership_id="membership-a", expected_revision=2, target_state="suspended",
        event_id="event-suspended", actor_id="manager-a",
        occurred_at=datetime(2027, 1, 1, 10, tzinfo=timezone.utc),
        reason_category="access_review",
    )
    return store


def test_pages_are_bounded_ordered_and_resume_without_duplicates(tmp_path):
    store = setup_store(tmp_path)
    first = list_membership_event_page(
        store, business_id="business-a", venue_id="venue-a",
        membership_id="membership-a", limit=2,
    )
    assert [event["revision"] for event in first["events"]] == [1, 2]
    assert first["has_more"] is True
    assert first["next_after_revision"] == 2

    second = list_membership_event_page(
        store, business_id="business-a", venue_id="venue-a",
        membership_id="membership-a", after_revision=first["next_after_revision"], limit=2,
    )
    assert [event["revision"] for event in second["events"]] == [3]
    assert second["has_more"] is False
    assert second["next_after_revision"] is None


def test_page_is_scoped_and_unknown_membership_is_empty(tmp_path):
    store = setup_store(tmp_path)
    result = list_membership_event_page(
        store, business_id="business-a", venue_id="venue-b",
        membership_id="membership-a",
    )
    assert result == {"events": [], "next_after_revision": None, "has_more": False}


@pytest.mark.parametrize("kwargs", [
    {"after_revision": -1}, {"after_revision": True},
    {"limit": 0}, {"limit": 101}, {"limit": True},
])
def test_invalid_cursor_and_page_size_are_rejected(tmp_path, kwargs):
    store = setup_store(tmp_path)
    with pytest.raises(ValueError):
        list_membership_event_page(
            store, business_id="business-a", venue_id="venue-a",
            membership_id="membership-a", **kwargs,
        )
