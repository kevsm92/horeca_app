from types import SimpleNamespace
import pytest

from staff_venue_transfer_policy import authorize_staff_venue_transfer

SOURCE = {"business_id": "biz-a", "venue_id": "venue-a",
          "staff_identity_id": "staff-1", "state": "active"}
DEST = {"business_id": "biz-a", "venue_id": "venue-b",
        "staff_identity_id": "staff-1", "state": "ended"}


def principal(**overrides):
    values = dict(authenticated=True, actor_id="manager-1",
                  capabilities=frozenset({"staff.membership.transfer"}),
                  authorized_venue_ids=frozenset({"venue-a", "venue-b"}))
    values.update(overrides)
    return SimpleNamespace(**values)


def test_authorized_same_business_transfer_returns_minimal_scope():
    scope = authorize_staff_venue_transfer(source_membership=SOURCE,
        destination_membership=DEST, destination_venue_id="venue-b", principal=principal(), business_id="biz-a")
    assert scope == {"staff_identity_id": "staff-1", "business_id": "biz-a",
        "source_venue_id": "venue-a", "destination_venue_id": "venue-b",
        "actor_id": "manager-1"}


def test_missing_destination_membership_is_allowed_for_creation():
    scope = authorize_staff_venue_transfer(source_membership=SOURCE,
        destination_membership=None, destination_venue_id="venue-b", principal=principal(), business_id="biz-a")
    assert scope["destination_venue_id"] == "venue-b"


@pytest.mark.parametrize("p", [principal(authenticated=False), principal(actor_id=" "),
    principal(capabilities=frozenset()), principal(authorized_venue_ids=frozenset({"venue-a"}))])
def test_auth_capability_and_both_venue_authorities_are_required(p):
    with pytest.raises(PermissionError):
        authorize_staff_venue_transfer(source_membership=SOURCE,
            destination_membership=DEST, destination_venue_id="venue-b", principal=p, business_id="biz-a")


def test_cross_business_transfer_is_denied():
    cross = {**DEST, "business_id": "biz-other"}
    with pytest.raises(PermissionError, match="transfer authority denied"):
        authorize_staff_venue_transfer(source_membership=SOURCE,
            destination_membership=cross, destination_venue_id="venue-b", principal=principal(), business_id="biz-a")


def test_non_active_source_and_non_ended_destination_are_rejected():
    with pytest.raises(ValueError, match="source membership must be active"):
        authorize_staff_venue_transfer(source_membership={**SOURCE, "state": "suspended"},
            destination_membership=DEST, destination_venue_id="venue-b", principal=principal(), business_id="biz-a")
    with pytest.raises(ValueError, match="destination membership must be absent or ended"):
        authorize_staff_venue_transfer(source_membership=SOURCE,
            destination_membership={**DEST, "state": "active"}, destination_venue_id="venue-b",
            principal=principal(), business_id="biz-a")


def test_destination_must_refer_to_same_staff_and_different_venue():
    with pytest.raises(PermissionError):
        authorize_staff_venue_transfer(source_membership=SOURCE,
            destination_membership={**DEST, "staff_identity_id": "other"}, destination_venue_id="venue-b",
            principal=principal(), business_id="biz-a")
    with pytest.raises(ValueError, match="venues must differ"):
        authorize_staff_venue_transfer(source_membership=SOURCE,
            destination_membership={**DEST, "venue_id": "venue-a"}, destination_venue_id="venue-a",
            principal=principal(), business_id="biz-a")
