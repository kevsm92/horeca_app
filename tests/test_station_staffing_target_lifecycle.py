from dataclasses import dataclass
from datetime import datetime, timezone, timedelta

import pytest

from horeca_ops.station_staffing_target_lifecycle import StationTargetLedger


@dataclass(frozen=True)
class Principal:
    authenticated: bool = True
    role: str = "manager"
    venue_id: str = "venue-a"
    staff_id: str = "manager-a"


NOW = datetime(2026, 12, 31, 8, tzinfo=timezone.utc)
STATIONS = {"kitchen": "venue-a", "bar": "venue-a", "other": "venue-b"}


def test_draft_requires_manager_and_venue_owned_stations():
    ledger = StationTargetLedger()
    with pytest.raises(PermissionError):
        ledger.create_draft(principal=Principal(role="employee"), target_set_id="weekly",
            station_targets={"kitchen": 2}, station_venue_by_id=STATIONS,
            expected_revision=0, created_at=NOW, reason="service plan")
    with pytest.raises(ValueError, match="does not belong"):
        ledger.create_draft(principal=Principal(), target_set_id="weekly",
            station_targets={"other": 2}, station_venue_by_id=STATIONS,
            expected_revision=0, created_at=NOW, reason="service plan")


def test_draft_validates_integer_counts_and_timezone():
    ledger = StationTargetLedger()
    for value in (True, -1, 1.5):
        with pytest.raises(ValueError, match="non-negative integers"):
            ledger.create_draft(principal=Principal(), target_set_id="weekly",
                station_targets={"kitchen": value}, station_venue_by_id=STATIONS,
                expected_revision=0, created_at=NOW, reason="service plan")
    with pytest.raises(ValueError, match="timezone-aware"):
        ledger.create_draft(principal=Principal(), target_set_id="weekly",
            station_targets={"kitchen": 2}, station_venue_by_id=STATIONS,
            expected_revision=0, created_at=datetime(2026, 12, 31), reason="service plan")


def test_approval_requires_separate_manager_and_exact_latest_revision():
    ledger = StationTargetLedger()
    draft = ledger.create_draft(principal=Principal(), target_set_id="weekly",
        station_targets={"kitchen": 2}, station_venue_by_id=STATIONS,
        expected_revision=0, created_at=NOW, reason="winter service")
    with pytest.raises(PermissionError, match="different manager"):
        ledger.approve(principal=Principal(), target_set_id="weekly", revision=draft.revision,
            expected_revision=1, effective_from=NOW, approved_at=NOW)
    with pytest.raises(RuntimeError, match="stale"):
        ledger.approve(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
            revision=draft.revision, expected_revision=0, effective_from=NOW, approved_at=NOW)
    approval = ledger.approve(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
        revision=draft.revision, expected_revision=1, effective_from=NOW, approved_at=NOW)
    assert approval.approved_by == "manager-b"


def test_effective_read_is_venue_scoped_and_historical():
    ledger = StationTargetLedger()
    draft = ledger.create_draft(principal=Principal(), target_set_id="weekly",
        station_targets={"kitchen": 2}, station_venue_by_id=STATIONS,
        expected_revision=0, created_at=NOW, reason="initial")
    ledger.approve(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
        revision=draft.revision, expected_revision=1, effective_from=NOW, approved_at=NOW)
    assert ledger.effective_at(principal=Principal(), target_set_id="weekly", at=NOW)[0] == draft
    assert ledger.effective_at(principal=Principal(venue_id="venue-b"), target_set_id="weekly", at=NOW) is None
    assert ledger.effective_at(principal=Principal(), target_set_id="weekly", at=NOW - timedelta(seconds=1)) is None


def test_new_revision_preserves_history_and_rejects_stale_or_non_monotonic_effective_date():
    ledger = StationTargetLedger()
    first = ledger.create_draft(principal=Principal(), target_set_id="weekly",
        station_targets={"kitchen": 2}, station_venue_by_id=STATIONS,
        expected_revision=0, created_at=NOW, reason="initial")
    ledger.approve(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
        revision=1, expected_revision=1, effective_from=NOW, approved_at=NOW)
    with pytest.raises(RuntimeError, match="stale"):
        ledger.create_draft(principal=Principal(), target_set_id="weekly",
            station_targets={"kitchen": 3}, station_venue_by_id=STATIONS,
            expected_revision=0, created_at=NOW, reason="stale")
    second = ledger.create_draft(principal=Principal(), target_set_id="weekly",
        station_targets={"kitchen": 3, "bar": 1}, station_venue_by_id=STATIONS,
        expected_revision=1, created_at=NOW + timedelta(hours=1), reason="updated service")
    with pytest.raises(RuntimeError, match="must follow"):
        ledger.approve(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
            revision=second.revision, expected_revision=2, effective_from=NOW, approved_at=NOW + timedelta(hours=1))
    ledger.approve(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
        revision=second.revision, expected_revision=2, effective_from=NOW + timedelta(days=1),
        approved_at=NOW + timedelta(days=1))
    historical, _ = ledger.effective_at(principal=Principal(), target_set_id="weekly", at=NOW)
    current, _ = ledger.effective_at(principal=Principal(), target_set_id="weekly", at=NOW + timedelta(days=2))
    assert historical == first and current == second
    assert len(ledger.audit_history(principal=Principal(), target_set_id="weekly")) == 4


def test_approval_is_single_use_and_audit_is_append_only():
    ledger = StationTargetLedger()
    draft = ledger.create_draft(principal=Principal(), target_set_id="weekly",
        station_targets={"kitchen": 2}, station_venue_by_id=STATIONS,
        expected_revision=0, created_at=NOW, reason="initial")
    ledger.approve(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
        revision=draft.revision, expected_revision=1, effective_from=NOW, approved_at=NOW)
    with pytest.raises(RuntimeError, match="already approved"):
        ledger.approve(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
            revision=draft.revision, expected_revision=1, effective_from=NOW + timedelta(days=1),
            approved_at=NOW + timedelta(days=1))
    assert [event.action for event in ledger.audit_history(principal=Principal(), target_set_id="weekly")] == [
        "draft_created", "approved"
    ]


def test_rejection_is_audited_and_cannot_be_approved_or_repeated():
    ledger = StationTargetLedger()
    draft = ledger.create_draft(principal=Principal(), target_set_id="weekly",
        station_targets={"kitchen": 2}, station_venue_by_id=STATIONS,
        expected_revision=0, created_at=NOW, reason="winter service")
    rejection = ledger.reject(principal=Principal(staff_id="manager-b"),
        target_set_id="weekly", revision=draft.revision, expected_revision=1,
        rejected_at=NOW + timedelta(minutes=5), reason="coverage assumptions need revision")
    assert rejection.rejected_by == "manager-b"
    assert rejection.reason == "coverage assumptions need revision"
    with pytest.raises(RuntimeError, match="already rejected"):
        ledger.reject(principal=Principal(staff_id="manager-c"),
            target_set_id="weekly", revision=1, expected_revision=1,
            rejected_at=NOW + timedelta(minutes=6), reason="second review")
    with pytest.raises(RuntimeError, match="cannot be approved"):
        ledger.approve(principal=Principal(staff_id="manager-c"), target_set_id="weekly",
            revision=1, expected_revision=1, effective_from=NOW + timedelta(hours=1),
            approved_at=NOW + timedelta(hours=1))
    events = ledger.audit_history(principal=Principal(), target_set_id="weekly")
    assert [event.action for event in events] == ["draft_created", "rejected"]
    assert events[-1].actor_id == "manager-b"


def test_rejection_requires_manager_reason_and_current_venue_revision():
    ledger = StationTargetLedger()
    draft = ledger.create_draft(principal=Principal(), target_set_id="weekly",
        station_targets={"kitchen": 2}, station_venue_by_id=STATIONS,
        expected_revision=0, created_at=NOW, reason="initial")
    with pytest.raises(PermissionError):
        ledger.reject(principal=Principal(role="employee"), target_set_id="weekly",
            revision=1, expected_revision=1, rejected_at=NOW, reason="not authorized")
    with pytest.raises(ValueError, match="reason"):
        ledger.reject(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
            revision=1, expected_revision=1, rejected_at=NOW, reason="  ")
    with pytest.raises(LookupError):
        ledger.reject(principal=Principal(venue_id="venue-b"), target_set_id="weekly",
            revision=1, expected_revision=1, rejected_at=NOW, reason="wrong venue")
    with pytest.raises(RuntimeError, match="stale"):
        ledger.reject(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
            revision=draft.revision, expected_revision=0, rejected_at=NOW, reason="stale review")
