from dataclasses import dataclass

import pytest

from employee_membership_history_read import employee_membership_history


@dataclass(frozen=True)
class Principal:
    authenticated: bool = True
    business_id: str = "business-a"
    venue_id: str = "venue-a"
    staff_identity_id: str = "identity-a"


class Store:
    def __init__(self, membership):
        self.membership = membership
        self.lookups = []

    def get(self, **kwargs):
        self.lookups.append(kwargs)
        return self.membership


def test_returns_only_own_membership_timeline_and_redacts_internal_metadata(monkeypatch):
    store = Store({"staff_identity_id": "identity-a"})
    observed = {}

    def page(_store, **kwargs):
        observed.update(kwargs)
        return {
            "events": [{
                "membership_id": "m1", "revision": 2, "from_state": "pending",
                "to_state": "active", "occurred_at": "2027-01-01T10:00:00Z",
                "actor_id": "manager-secret", "reason_category": "private-review-note",
            }],
            "next_after_revision": 2, "has_more": True,
        }

    monkeypatch.setattr("employee_membership_history_read.list_membership_event_page", page)
    result = employee_membership_history(
        store, principal=Principal(), membership_id="m1", after_revision=1, limit=10
    )
    assert result == {
        "events": [{
            "membership_id": "m1", "revision": 2, "from_state": "pending",
            "to_state": "active", "occurred_at": "2027-01-01T10:00:00Z",
        }],
        "next_after_revision": 2, "has_more": True,
        "data_scope": "own_membership_lifecycle_only",
    }
    assert "manager-secret" not in str(result)
    assert "private-review-note" not in str(result)
    assert observed == {
        "business_id": "business-a", "venue_id": "venue-a", "membership_id": "m1",
        "after_revision": 1, "limit": 10,
    }


@pytest.mark.parametrize("membership", [None, {"staff_identity_id": "identity-b"}])
def test_unknown_or_foreign_membership_is_indistinguishable_empty_page(monkeypatch, membership):
    store = Store(membership)
    monkeypatch.setattr(
        "employee_membership_history_read.list_membership_event_page",
        lambda *_a, **_k: pytest.fail("must not read foreign membership events"),
    )
    assert employee_membership_history(
        store, principal=Principal(), membership_id="m1"
    ) == {"events": [], "next_after_revision": None, "has_more": False}


@pytest.mark.parametrize("principal", [
    Principal(authenticated=False),
    Principal(business_id=""),
    Principal(venue_id=""),
    Principal(staff_identity_id=""),
])
def test_authentication_and_trusted_scope_fail_before_lookup(principal):
    store = Store({"staff_identity_id": "identity-a"})
    with pytest.raises(PermissionError):
        employee_membership_history(store, principal=principal, membership_id="m1")
    assert store.lookups == []


def test_blank_membership_id_rejected_before_lookup():
    store = Store({"staff_identity_id": "identity-a"})
    with pytest.raises(ValueError):
        employee_membership_history(store, principal=Principal(), membership_id=" ")
    assert store.lookups == []
