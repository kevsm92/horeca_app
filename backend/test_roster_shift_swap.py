import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from roster_shift_swap import prepare_shift_swap


class SwapTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="v1")
        t = datetime(2026, 11, 30, 9, tzinfo=timezone.utc)
        self.snapshot = dict(venue_id="v1", status="draft", revision=4, shifts=[
            dict(id="a", venue_id="v1", staff_id="s1", start_utc=t, end_utc=t + timedelta(hours=2)),
            dict(id="b", venue_id="v1", staff_id="s2", start_utc=t, end_utc=t + timedelta(hours=2))])
        self.staff = [dict(id="s1", venue_id="v1"), dict(id="s2", venue_id="v1")]

    def swap(self, **changes):
        params = dict(principal=self.manager, snapshot=self.snapshot, expected_revision=4,
                      first_id="a", second_id="b", staff=self.staff)
        params.update(changes)
        return prepare_shift_swap(**params)

    def test_swap_is_preview_and_does_not_mutate(self):
        result = self.swap()
        self.assertEqual([s["staff_id"] for s in result["shifts"]], ["s2", "s1"])
        self.assertEqual(self.snapshot["shifts"][0]["staff_id"], "s1")
        self.assertEqual(result["next_revision"], 5)
        self.assertTrue(result["requires_atomic_compare_and_swap"])
        self.assertTrue(result["requires_human_review"])

    def test_auth_tenant_revision_and_status(self):
        for p in [SimpleNamespace(authenticated=False, role="manager", venue_id="v1"),
                  SimpleNamespace(authenticated=True, role="staff", venue_id="v1"),
                  SimpleNamespace(authenticated=True, role="manager", venue_id="v2")]:
            with self.assertRaises(PermissionError):
                self.swap(principal=p)
        for rev in (3, True):
            with self.assertRaises(ValueError):
                self.swap(expected_revision=rev)
        with self.assertRaises(ValueError):
            self.swap(snapshot=dict(self.snapshot, status="published"))

    def test_foreign_duplicate_and_missing(self):
        with self.assertRaises(ValueError):
            self.swap(staff=[dict(id="s1", venue_id="v1"), dict(id="s2", venue_id="v2")])
        with self.assertRaises(ValueError):
            self.swap(snapshot=dict(self.snapshot, shifts=[self.snapshot["shifts"][0]] * 2))
        with self.assertRaises(ValueError):
            self.swap(second_id="absent")

    def test_overlap_and_naive_time_rejected(self):
        t = self.snapshot["shifts"][0]["start_utc"]
        third = dict(id="c", venue_id="v1", staff_id="s2", start_utc=t, end_utc=t + timedelta(hours=1))
        with self.assertRaisesRegex(ValueError, "overlapping"):
            self.swap(snapshot=dict(self.snapshot, shifts=self.snapshot["shifts"] + [third]))
        invalid = [dict(self.snapshot["shifts"][0], start_utc=t.replace(tzinfo=None)), self.snapshot["shifts"][1]]
        with self.assertRaisesRegex(ValueError, "interval"):
            self.swap(snapshot=dict(self.snapshot, shifts=invalid))


if __name__ == "__main__":
    unittest.main()
