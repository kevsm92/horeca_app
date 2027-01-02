import unittest
from datetime import datetime, timezone, timedelta
from manager_presence_view import manager_presence_view

UTC = timezone.utc
NOW = datetime(2026, 12, 26, 15, 0, tzinfo=UTC)

def roster():
    return {"venue_id":"venue-a","staff":[
        {"id":"a","name":"Fictional Ada","station":"Kitchen","shifts":[
            {"id":"s1","start":"2026-12-26T14:00:00+00:00","end":"2026-12-26T18:00:00+00:00"}]},
        {"id":"b","name":"Fictional Bea","station":"Bar","shifts":[
            {"id":"s2","start":"2026-12-26T16:00:00+00:00","end":"2026-12-26T20:00:00+00:00"}]},
    ]}

def state(venue="venue-a", attendance_state="working", integrity="consistent"):
    return {"venue_id":venue,"attendance_state":attendance_state,
            "integrity_status":integrity,"generated_at":NOW-timedelta(minutes=1)}

class ManagerPresenceViewTests(unittest.TestCase):
    def test_schedule_never_implies_presence(self):
        result=manager_presence_view(roster_snapshot=roster(),attendance_by_staff=None,now=NOW)
        self.assertEqual(result["actual_present_count"],0)
        self.assertEqual(result["scheduled_now_count"],1)
        self.assertEqual(result["staff"][0]["attendance_state"],"unknown")
        self.assertFalse(result["staff"][0]["is_actually_present"])

    def test_actual_attendance_and_schedule_are_independent(self):
        result=manager_presence_view(roster_snapshot=roster(),
            attendance_by_staff={"a":state(),"b":state(attendance_state="off")},now=NOW)
        self.assertEqual(result["actual_present_count"],1)
        self.assertEqual(result["scheduled_now_count"],1)
        self.assertTrue(result["staff"][0]["is_actually_present"])
        self.assertFalse(result["staff"][1]["is_actually_present"])
        self.assertFalse(result["staff"][1]["is_scheduled_now"])

    def test_inconsistent_projection_never_counts_as_present(self):
        result=manager_presence_view(roster_snapshot=roster(),
            attendance_by_staff={"a":state(integrity="inconsistent")},now=NOW)
        self.assertEqual(result["actual_present_count"],0)
        self.assertEqual(result["staff"][0]["attendance_integrity"],"inconsistent")

    def test_cross_venue_attendance_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"cross-venue"):
            manager_presence_view(roster_snapshot=roster(),
                attendance_by_staff={"a":state(venue="venue-b")},now=NOW)

    def test_naive_now_rejected(self):
        with self.assertRaisesRegex(ValueError,"timezone-aware"):
            manager_presence_view(roster_snapshot=roster(),attendance_by_staff=None,
                now=datetime(2026,12,26,15))

    def test_future_attendance_snapshot_rejected(self):
        future=dict(state(),generated_at=NOW+timedelta(seconds=1))
        with self.assertRaisesRegex(ValueError,"future"):
            manager_presence_view(roster_snapshot=roster(),
                attendance_by_staff={"a":future},now=NOW)

if __name__ == "__main__":
    unittest.main()
