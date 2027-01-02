import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from manager_kitchen_age_bands import kitchen_age_bands


class KitchenAgeBandTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 1, 19, tzinfo=timezone.utc)
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")

    def ticket(self, ident, minutes, state="queued", venue="fictional-a"):
        return {"id": ident, "venue_id": venue, "status": state,
                "created_at": self.now - timedelta(minutes=minutes)}

    def run_kpi(self, tickets):
        return kitchen_age_bands(principal=self.manager, tickets=tickets, as_of=self.now, warning_minutes=15)

    def test_age_bands_and_completed_excluded(self):
        data = self.run_kpi([self.ticket("a", 14), self.ticket("b", 15),
                             self.ticket("c", 35, "ready"), self.ticket("d", 90, "handed_off"),
                             self.ticket("foreign", 50, venue="fictional-b")])
        self.assertEqual(data["metrics"], {"within_warning": 1, "at_or_over_warning": 2, "oldest_open_minutes": 35})
        self.assertFalse(data["is_live"])

    def test_missing_is_not_zero(self):
        self.assertIsNone(self.run_kpi(None)["metrics"]["at_or_over_warning"])
        self.assertEqual(self.run_kpi([])["metrics"]["at_or_over_warning"], 0)

    def test_auth_and_input_rejections(self):
        with self.assertRaises(PermissionError):
            kitchen_age_bands(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"),
                              tickets=[], as_of=self.now, warning_minutes=15)
        for tickets in ([self.ticket("a", -1)], [self.ticket("a", 1), self.ticket("a", 2)],
                        [self.ticket("a", 1, "unknown")]):
            with self.assertRaises(ValueError):
                self.run_kpi(tickets)
        with self.assertRaises(ValueError):
            kitchen_age_bands(principal=self.manager, tickets=[], as_of=self.now, warning_minutes=True)


if __name__ == "__main__":
    unittest.main()
