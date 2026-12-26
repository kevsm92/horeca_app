import unittest
from datetime import date, datetime
from types import SimpleNamespace
from manager_roster_station_grid import station_week_grid

P = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')

def shift(id, venue, station, staff, start, end):
    return dict(id=id, venue_id=venue, station=station, staff_id=staff,
                start_utc=datetime.fromisoformat(start), end_utc=datetime.fromisoformat(end))

class GridTests(unittest.TestCase):
    def test_cross_midnight_and_dst_week(self):
        rows = [shift('a', 'fictional-a', 'bar', 'alice', '2027-03-27T22:30:00+00:00', '2027-03-28T02:30:00+00:00'),
                shift('b', 'fictional-a', 'bar', 'alice', '2027-03-28T10:00:00+00:00', '2027-03-28T11:00:00+00:00'),
                shift('c', 'fictional-b', 'bar', 'bob', '2027-03-28T10:00:00+00:00', '2027-03-28T11:00:00+00:00')]
        result = station_week_grid(principal=P, shifts=rows, monday=date(2027,3,22))
        self.assertEqual(result['stations'][0]['scheduled_unique_staff_by_day'], [0,0,0,0,0,1,1])
        self.assertEqual(result['actual_presence'], 'unknown')
    def test_auth_and_invalid(self):
        with self.assertRaises(PermissionError):
            station_week_grid(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), shifts=[], monday=date(2027,3,22))
        with self.assertRaises(ValueError):
            station_week_grid(principal=P, shifts=[], monday=date(2027,3,23))
        s = shift('x', 'fictional-a', 'kitchen', 'alice', '2027-03-22T10:00:00+00:00', '2027-03-22T11:00:00+00:00')
        with self.assertRaises(ValueError):
            station_week_grid(principal=P, shifts=[s,s], monday=date(2027,3,22))
        self.assertEqual(station_week_grid(principal=P, shifts=[], monday=date(2027,3,22))['stations'], [])

if __name__ == '__main__':
    unittest.main()
