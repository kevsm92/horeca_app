from dataclasses import dataclass

import pytest

from staff_membership_history_read import (
    HISTORY_READ_CAPABILITY,
    manager_membership_history,
)


@dataclass(frozen=True)
class Principal:
    authenticated: bool = True
    business_id: str = "business-a"
    venue_id: str = "venue-a"
    role: str = "manager"
    capabilities: frozenset = frozenset({HISTORY_READ_CAPABILITY})


class Store:
    def __init__(self, membership=None):
        self.membership = membership
        self.lookups = []

    def get(self, **kwargs):
        self.lookups.append(kwargs)
        return self.membership


def test_manager_history_uses_only_server_resolved_scope_and_bounded_page(monkeypatch):
    store = Store({"membership_id": "m1"})
    observed = {}

    def page(_store, **kwargs):
        observed.update(kwargs)
        return {"events": [{"revision": 2}], "next_after_revision": None, "has_more": False}

    monkeypatch.setattr("staff_membership_history_read.list_membership_event_page", page)
    result = manager_membership_history(
        store, principal=Principal(), membership_id="m1", after_revision=1, limit=10
    )
    assert result["events"][0]["revision"] == 2
    assert store.lookups == [{
        "business_id": "business-a", "venue_id": "venue-a", "membership_id": "m1"
    }]
    assert observed == {
        "business_id": "business-a", "venue_id": "venue-a", "membership_id": "m1",
        "after_revision": 1, "limit": 10,
    }


def test_unknown_or_out_of_scope_membership_is_indistinguishable_empty_page(monkeypatch):
    store = Store(None)
    monkeypatch.setattr(
        "staff_membership_history_read.list_membership_event_page",
        lambda *_a, **_k: pytest.fail("must not read events for missing membership"),
    )
    assert manager_membership_history(store, principal=Principal(), membership_id="not-found") == {
        "events": [], "next_after_revision": None, "has_more": False
    }


@pytest.mark.parametrize("principal", [
    Principal(authenticated=False),
    Principal(role="employee"),
    Principal(capabilities=frozenset()),
    Principal(venue_id=""),
    Principal(business_id=""),
])
def test_unauthorized_principal_fails_before_store_lookup(principal):
    store = Store({"membership_id": "m1"})
    with pytest.raises(PermissionError):
        manager_membership_history(store, principal=principal, membership_id="m1")
    assert store.lookups == []


def test_blank_membership_id_rejected():
    store = Store()
    with pytest.raises(ValueError):
        manager_membership_history(store, principal=Principal(), membership_id=" ")
    assert store.lookups == []
