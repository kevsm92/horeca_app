import unittest
from datetime import datetime, timezone, timedelta
from roster_attendance_projection import attendance_by_shift

T = datetime(2026, 12, 1, 18, tzinfo=timezone.utc)

def event(venue, shift, kind, at=T):
    return {"venue_id": venue, "shift_id": shift, "kind": kind, "at": at}

class AttendanceTests(unittest.TestCase):
    def project(self, events):
        return attendance_by_shift(venue_id="fictional-a", shift_ids=["s1", "s2"], punch_events=events, as_of=T)

    def test_schedule_without_punch_is_unknown(self):
        self.assertEqual(self.project([]), {"s1": None, "s2": None})

    def test_in_then_out(self):
        self.assertEqual(self.project([event("fictional-a", "s1", "clock_in", T-timedelta(minutes=2)),
                                       event("fictional-a", "s1", "clock_out")])["s1"], False)

    def test_out_of_order_input_uses_event_time(self):
        self.assertTrue(self.project([event("fictional-a", "s1", "clock_in"),
                                      event("fictional-a", "s1", "clock_out", T-timedelta(minutes=2))])["s1"])

    def test_cross_venue_and_future_excluded(self):
        self.assertIsNone(self.project([event("fictional-b", "s1", "clock_in"),
                                        event("fictional-a", "s1", "clock_in", T+timedelta(seconds=1))])["s1"])

    def test_rejects_naive_and_conflicting(self):
        with self.assertRaises(ValueError):
            attendance_by_shift(venue_id="fictional-a", shift_ids=["s1"], punch_events=[], as_of=T.replace(tzinfo=None))
        with self.assertRaises(ValueError):
            self.project([event("fictional-a", "s1", "clock_in"), event("fictional-a", "s1", "clock_out")])

if __name__ == "__main__":
    unittest.main()
