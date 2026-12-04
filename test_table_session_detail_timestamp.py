import unittest
from table_session_detail_projection import project_table_session_detail


def fixtures():
    return (
        {"table_id": "t1", "venue_id": "v1", "label": "T1", "seat_capacity": 4},
        {"session_id": "s1", "venue_id": "v1", "table_id": "t1",
         "guest_count": 2, "started_at": "2026-12-04T18:30:00+01:00", "revision": 7},
    )


class SeatingTimestampOffsetTests(unittest.TestCase):
    def test_accepts_explicit_positive_negative_and_utc_offsets(self):
        table, session = fixtures()
        for value in ("2026-12-04T18:30:00+01:00",
                      "2026-12-04T12:30:00-05:00",
                      "2026-12-04T17:30:00Z"):
            with self.subTest(value=value):
                session["started_at"] = value
                result = project_table_session_detail(table, session, [])
                self.assertEqual(result["occupancy"]["started_at"], value)

    def test_rejects_naive_timestamp(self):
        table, session = fixtures()
        session["started_at"] = "2026-12-04T18:30:00"
        with self.assertRaisesRegex(ValueError, "explicit UTC offset"):
            project_table_session_detail(table, session, [])

    def test_rejects_malformed_or_empty_timestamp(self):
        table, session = fixtures()
        for value in ("", "not-a-date", "2026-02-30T12:00:00+01:00"):
            with self.subTest(value=value):
                session["started_at"] = value
                with self.assertRaisesRegex(ValueError, "explicit UTC offset"):
                    project_table_session_detail(table, session, [])


if __name__ == "__main__":
    unittest.main()
