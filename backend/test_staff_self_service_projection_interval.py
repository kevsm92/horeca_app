import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from staff_self_service_projection import employee_self_service

class ShiftIntervalIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.p=SimpleNamespace(authenticated=True,venue_id="v1",staff_id="s1")
        self.profile={"venue_id":"v1","staff_id":"s1"}
        self.now=datetime(2026,12,11,7,tzinfo=timezone.utc)
    def call_with(self,start,end):
        return employee_self_service(principal=self.p,venue_id="v1",staff_id="s1",
            profile=self.profile,shifts=[{"venue_id":"v1","staff_id":"s1","shift_id":"x",
            "starts_at":start,"ends_at":end}],attendance_events=[],availability_requests=[],
            generated_at=self.now)
    def test_equal_and_negative_intervals_rejected(self):
        for a,b in [("2026-12-11T09:00:00Z","2026-12-11T09:00:00Z"),
                    ("2026-12-11T10:00:00Z","2026-12-11T09:00:00Z")]:
            with self.subTest(a=a,b=b), self.assertRaisesRegex(ValueError,"after"):
                self.call_with(a,b)
    def test_dst_fallback_uses_absolute_instants(self):
        result=self.call_with("2026-10-25T02:30:00+02:00","2026-10-25T02:15:00+01:00")
        self.assertEqual(len(result["upcoming_shifts"]),1)
    def test_naive_timestamp_rejected(self):
        with self.assertRaisesRegex(ValueError,"timezone"):
            self.call_with("2026-12-11T09:00:00","2026-12-11T17:00:00Z")
if __name__=="__main__":
    unittest.main()
