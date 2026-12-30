from datetime import datetime, timedelta, timezone
import pytest
from horeca_ops.station_coverage import ShiftCoverageRecord, aggregate_station_coverage
NOW = datetime(2026, 12, 30, 1, 0, tzinfo=timezone.utc)
def shift(staff="s1", venue="v1", station="kitchen", **kw):
    values = dict(staff_id=staff, venue_id=venue, station_id=station, starts_at=NOW-timedelta(hours=1), ends_at=NOW+timedelta(hours=1))
    values.update(kw)
    return ShiftCoverageRecord(**values)
def test_scheduled_shift_does_not_imply_presence():
    r=aggregate_station_coverage(records=[shift()],server_venue_id="v1",at=NOW)
    assert (r[0].scheduled_staff,r[0].actually_present_staff)==(1,0)
def test_explicit_open_kiosk_punch_counts_as_present():
    r=aggregate_station_coverage(records=[shift(clocked_in_at=NOW-timedelta(minutes=5))],server_venue_id="v1",at=NOW)
    assert (r[0].scheduled_staff,r[0].actually_present_staff)==(1,1)
def test_clocked_out_staff_not_present():
    r=aggregate_station_coverage(records=[shift(clocked_in_at=NOW-timedelta(hours=1),clocked_out_at=NOW-timedelta(minutes=1))],server_venue_id="v1",at=NOW)
    assert r[0].actually_present_staff==0
def test_foreign_venue_records_are_not_counted():
    assert aggregate_station_coverage(records=[shift(venue="v2")],server_venue_id="v1",at=NOW)==()
def test_duplicate_shifts_do_not_double_count_staff_per_station():
    r=aggregate_station_coverage(records=[shift(),shift()],server_venue_id="v1",at=NOW)
    assert r[0].scheduled_staff==1
def test_staff_on_two_stations_is_counted_once_per_station():
    r=aggregate_station_coverage(records=[shift(station="bar"),shift(station="kitchen")],server_venue_id="v1",at=NOW)
    assert [(x.station_id,x.scheduled_staff) for x in r]==[("bar",1),("kitchen",1)]
def test_inactive_shift_is_excluded():
    s=shift(starts_at=NOW-timedelta(hours=2),ends_at=NOW-timedelta(hours=1))
    assert aggregate_station_coverage(records=[s],server_venue_id="v1",at=NOW)==()
def test_naive_timestamp_and_invalid_shift_are_rejected():
    with pytest.raises(ValueError,match="at must be timezone-aware"):
        aggregate_station_coverage(records=[],server_venue_id="v1",at=datetime(2026,12,30))
    with pytest.raises(ValueError,match="shift end must be after shift start"):
        aggregate_station_coverage(records=[shift(starts_at=NOW,ends_at=NOW)],server_venue_id="v1",at=NOW)
def test_future_clock_in_is_rejected():
    with pytest.raises(ValueError,match="clock-in cannot be in the future"):
        aggregate_station_coverage(records=[shift(clocked_in_at=NOW+timedelta(seconds=1))],server_venue_id="v1",at=NOW)
def test_clock_out_requires_clock_in():
    with pytest.raises(ValueError,match="clock-out requires a clock-in"):
        aggregate_station_coverage(records=[shift(clocked_out_at=NOW)],server_venue_id="v1",at=NOW)
