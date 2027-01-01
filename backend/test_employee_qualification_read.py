import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from employee_qualification_read import employee_qualification_read

UTC = timezone.utc
NOW = datetime(2027, 1, 1, 12, tzinfo=UTC)
P = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a")
OWN = {"record_id":"q1", "venue_id":"venue-a", "staff_id":"staff-a",
       "code":"FOOD-HYGIENE", "version":"v2", "status":"verified",
       "valid_from":NOW-timedelta(days=1), "valid_until":NOW+timedelta(days=30),
       "reviewer_id":"private-manager", "evidence_uri":"private://doc"}
OTHER = {**OWN, "record_id":"q2", "staff_id":"staff-b", "code":"FIRST-AID"}
FOREIGN = {**OWN, "record_id":"q3", "venue_id":"venue-b"}


def read(**kwargs):
    args = dict(principal=P, records=[OWN, OTHER, FOREIGN], as_of=NOW)
    args.update(kwargs)
    return employee_qualification_read(**args)


class EmployeeQualificationReadTests(unittest.TestCase):
    def test_returns_own_status_and_validity_only(self):
        result = read()
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["qualifications"][0]["status"], "verified")
        self.assertEqual(result["data_scope"], "own_qualification_status_only")

    def test_redacts_evidence_and_reviewer_metadata(self):
        result = str(read())
        for private in ("private-manager", "private://doc", "reviewer_id", "evidence_uri", "staff_id", "venue_id"):
            self.assertNotIn(private, result)

    def test_foreign_employee_and_venue_are_not_disclosed(self):
        result = read()
        self.assertEqual(result["count"], 1)
        self.assertNotIn("FIRST-AID", str(result))

    def test_expired_and_not_yet_valid_are_distinct(self):
        expired = {**OWN, "record_id":"expired", "valid_until":NOW-timedelta(seconds=1)}
        future = {**OWN, "record_id":"future", "valid_from":NOW+timedelta(seconds=1)}
        statuses = {x["record_id"]:x["status"] for x in read(records=[expired, future])["qualifications"]}
        self.assertEqual(statuses, {"expired":"expired", "future":"not_yet_valid"})

    def test_unverified_suspended_and_revoked_remain_explicit(self):
        rows = [{**OWN, "record_id":s, "status":s} for s in ("unverified", "suspended", "revoked")]
        statuses = {x["status"] for x in read(records=rows)["qualifications"]}
        self.assertEqual(statuses, {"unverified", "suspended", "revoked"})

    def test_requires_authentication_and_trusted_scope(self):
        for principal in (SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a"),
                          SimpleNamespace(authenticated=True, venue_id="", staff_id="staff-a"),
                          SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id=None)):
            with self.assertRaises(PermissionError):
                read(principal=principal)

    def test_rejects_naive_times_bad_ranges_duplicate_ids_and_bad_limit(self):
        with self.assertRaises(ValueError):
            read(as_of=datetime(2027, 1, 1, 12))
        with self.assertRaises(ValueError):
            read(records=[{**OWN, "valid_from":NOW, "valid_until":NOW}])
        with self.assertRaises(ValueError):
            read(records=[OWN, OWN])
        for limit in (0, 201, True, "10"):
            with self.assertRaises(ValueError):
                read(limit=limit)

    def test_does_not_mutate_source_records(self):
        before = dict(OWN)
        read()
        self.assertEqual(OWN, before)

    def test_renewal_attention_is_inclusive_and_non_authoritative(self):
        due = {**OWN, "record_id":"due", "valid_until":NOW+timedelta(days=30)}
        beyond = {**OWN, "record_id":"beyond", "valid_until":NOW+timedelta(days=30, seconds=1)}
        expired = {**OWN, "record_id":"expired", "valid_until":NOW-timedelta(seconds=1)}
        rows = read(records=[due, beyond, expired])["qualifications"]
        flags = {row["record_id"]: row["renewal_attention"] for row in rows}
        self.assertEqual(flags, {"beyond":False, "due":True, "expired":False})
        self.assertEqual({row["status"] for row in rows}, {"verified", "expired"})

    def test_renewal_attention_only_applies_to_verified_records(self):
        rows = [{**OWN, "record_id":s, "status":s, "valid_until":NOW+timedelta(days=1)}
                for s in ("unverified", "suspended", "revoked")]
        self.assertFalse(any(row["renewal_attention"] for row in read(records=rows)["qualifications"]))

    def test_renewal_window_is_bounded_and_rejects_bool(self):
        for value in (-1, 366, True, "30"):
            with self.assertRaises(ValueError):
                read(renewal_window_days=value)
        self.assertFalse(read(renewal_window_days=0)["qualifications"][0]["renewal_attention"])


if __name__ == "__main__":
    unittest.main()
