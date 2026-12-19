import pytest

from horeca_ops.staff_directory import StaffIdentity, list_venue_staff


def test_directory_is_venue_scoped_and_excludes_inactive_by_default():
    people = [
        StaffIdentity("s2", "venue-a", "Alex", "staff"),
        StaffIdentity("s1", "venue-a", "Morgan", "manager"),
        StaffIdentity("s3", "venue-a", "Retired", "staff", active=False),
        StaffIdentity("s4", "venue-b", "Other venue", "staff"),
    ]
    assert [p.staff_id for p in list_venue_staff(people, venue_id="venue-a")] == ["s2", "s1"]
    assert [p.staff_id for p in list_venue_staff(people, venue_id="venue-b")] == ["s4"]


def test_inactive_records_require_explicit_inclusion():
    person = StaffIdentity("s1", "venue-a", "Former", "staff", active=False)
    assert list_venue_staff([person], venue_id="venue-a") == ()
    assert list_venue_staff([person], venue_id="venue-a", include_inactive=True) == (person,)


@pytest.mark.parametrize("role", ["root", "payroll_admin", "", None])
def test_rejects_unrecognized_roles(role):
    with pytest.raises(ValueError, match="allowed HORECA staff role"):
        StaffIdentity("s1", "venue-a", "Synthetic", role)


@pytest.mark.parametrize("field", ["staff_id", "venue_id", "display_name"])
def test_rejects_blank_identity_fields(field):
    values = dict(staff_id="s1", venue_id="venue-a", display_name="Synthetic", role="staff")
    values[field] = " "
    with pytest.raises(ValueError, match=f"{field} must be a non-empty string"):
        StaffIdentity(**values)


def test_rejects_invalid_scope_and_flags():
    with pytest.raises(ValueError, match="venue_id must be a non-empty string"):
        list_venue_staff([], venue_id=" ")
    with pytest.raises(ValueError, match="include_inactive must be a boolean"):
        list_venue_staff([], venue_id="venue-a", include_inactive=1)
