from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from employee_shift_receipt_history import employee_shift_receipt_history

UTC = timezone.utc
NOW = datetime(2027, 1, 2, 18, tzinfo=UTC)
PRINCIPAL = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a")
OWN_1 = {
    "acknowledgement_id": "ack-1", "event_id": "event-1",
    "venue_id": "venue-a", "staff_id": "staff-a", "shift_id": "shift-1",
    "publication_revision": 2, "acknowledged_at": (NOW - timedelta(hours=1)).isoformat(),
    "meaning": "receipt_only_not_shift_acceptance",
}
OWN_2 = {
    **OWN_1, "acknowledgement_id": "ack-2", "event_id": "event-2",
    "shift_id": "shift-2", "publication_revision": 3,
    "acknowledged_at": NOW.isoformat(),
}
OTHER_EMPLOYEE = {**OWN_1, "acknowledgement_id": "other", "event_id": "other-event",
                  "staff_id": "staff-b"}
OTHER_VENUE = {**OWN_1, "acknowledgement_id": "foreign", "event_id": "foreign-event",
               "venue_id": "venue-b"}


def read(**overrides):
    args = dict(principal=PRINCIPAL, receipts=[OWN_1, OTHER_EMPLOYEE, OTHER_VENUE, OWN_2],
                start_at=NOW - timedelta(days=7), end_at=NOW + timedelta(days=1),
                generated_at=NOW)
    args.update(overrides)
    return employee_shift_receipt_history(**args)


def test_returns_only_own_receipts_newest_first_and_preserves_exact_revision():
    result = read()
    assert result["count"] == 2
    assert [item["acknowledgement_id"] for item in result["receipts"]] == ["ack-2", "ack-1"]
    assert result["receipts"][0]["publication_revision"] == 3
    assert result["receipts"][0]["meaning"] == "receipt_only_not_shift_acceptance"
    assert result["data_scope"] == "own_shift_receipts_only"


def test_does_not_disclose_other_employee_or_venue_fields():
    result = read()
    serialized = str(result)
    assert "staff-b" not in serialized
    assert "venue-b" not in serialized
    assert "manager_notes" not in serialized
    assert "pay_rate" not in serialized


def test_empty_history_is_explicit_empty_list():
    result = read(receipts=[])
    assert result["receipts"] == []
    assert result["count"] == 0


def test_stable_identifier_tiebreak_for_equal_timestamps():
    a = {**OWN_1, "acknowledgement_id": "ack-a", "event_id": "event-a"}
    b = {**OWN_1, "acknowledgement_id": "ack-b", "event_id": "event-b"}
    assert [x["acknowledgement_id"] for x in read(receipts=[a, b])["receipts"]] == [
        "ack-b", "ack-a"
    ]


def test_duplicate_acknowledgement_or_event_ids_rejected():
    with pytest.raises(ValueError):
        read(receipts=[OWN_1, {**OWN_2, "acknowledgement_id": OWN_1["acknowledgement_id"]}])
    with pytest.raises(ValueError):
        read(receipts=[OWN_1, {**OWN_2, "event_id": OWN_1["event_id"]}])


def test_rejects_unauthenticated_or_missing_trusted_identity():
    for principal in (
        SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a"),
        SimpleNamespace(authenticated=True, venue_id="", staff_id="staff-a"),
        SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id=None),
    ):
        with pytest.raises(PermissionError):
            read(principal=principal)


def test_rejects_invalid_revision_semantics_and_naive_timestamp():
    with pytest.raises(ValueError):
        read(receipts=[{**OWN_1, "publication_revision": True}])
    with pytest.raises(ValueError):
        read(receipts=[{**OWN_1, "meaning": "accepted_shift"}])
    with pytest.raises(ValueError):
        read(receipts=[{**OWN_1, "acknowledged_at": "2027-01-02T18:00:00"}])


def test_rejects_naive_or_oversized_window_and_boolean_limit():
    with pytest.raises(ValueError):
        read(start_at=datetime(2027, 1, 1, 12))
    with pytest.raises(ValueError):
        read(end_at=NOW - timedelta(days=1))
    with pytest.raises(ValueError):
        read(end_at=NOW + timedelta(days=94))
    with pytest.raises(ValueError):
        read(limit=True)


def test_limit_is_bounded_and_no_extra_fields_are_returned():
    result = read(limit=1)
    assert result["count"] == 1
    assert set(result["receipts"][0]) == {
        "acknowledgement_id", "event_id", "shift_id", "publication_revision",
        "acknowledged_at", "meaning",
    }
