import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from backend.roster_preview_token import preview_token


class PreviewTokenTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
        self.start = datetime(2026, 11, 30, 8, tzinfo=timezone.utc)
        self.shift = dict(id="s1", venue_id="fictional-a", staff_id="synthetic-1", station="bar",
                          start_utc=self.start, end_utc=self.start + timedelta(hours=4))

    def token(self, shifts, revision=1, principal=None):
        return preview_token(principal=principal or self.principal, revision=revision, shifts=shifts)

    def test_order_independent_and_no_presence_claim(self):
        other = {**self.shift, "id": "s2", "staff_id": "synthetic-2"}
        self.assertEqual(self.token([self.shift, other]), self.token([other, self.shift]))
        self.assertEqual(self.token([self.shift])["actual_presence"], "unknown")

    def test_changes_invalidate_preview(self):
        original = self.token([self.shift])["fingerprint_sha256"]
        for changed in ([{**self.shift, "station": "kitchen"}], [{**self.shift, "end_utc": self.start + timedelta(hours=5)}]):
            self.assertNotEqual(original, self.token(changed)["fingerprint_sha256"])
        self.assertNotEqual(original, self.token([self.shift], revision=2)["fingerprint_sha256"])

    def test_venue_isolation(self):
        foreign = {**self.shift, "venue_id": "fictional-b"}
        self.assertEqual(self.token([self.shift]), self.token([self.shift, foreign]))
        self.assertNotEqual(self.token([self.shift]), self.token([self.shift], principal=SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-b")))

    def test_authorization_and_invalid_input(self):
        with self.assertRaises(PermissionError):
            self.token([], principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"))
        for revision in (-1, True):
            with self.assertRaises(ValueError):
                self.token([], revision=revision)
        with self.assertRaises(ValueError):
            self.token([self.shift, self.shift])
        with self.assertRaises(ValueError):
            self.token([{**self.shift, "start_utc": self.start.replace(tzinfo=None)}])


if __name__ == "__main__":
    unittest.main()
