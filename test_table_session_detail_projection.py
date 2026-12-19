import unittest
from table_session_detail_projection import project_table_session_detail


def fixtures():
    return (
        {"table_id": "t1", "venue_id": "v1", "label": "T1", "seat_capacity": 4},
        {"session_id": "s1", "venue_id": "v1", "table_id": "t1",
         "guest_count": 2, "started_at": "2026-12-04T18:30:00+01:00", "revision": 7},
    )


def order_line():
    return {"line_id": "l1", "session_id": "s1", "item_name": "Soup",
            "quantity": 2, "unit_price_cents": 650,
            "order_state": "served", "verified": True}


class TableSessionDetailProjectionTests(unittest.TestCase):
    def test_projects_verified_orders_and_integer_cent_subtotal(self):
        table, session = fixtures()
        result = project_table_session_detail(table, session, [order_line()])
        self.assertEqual(result["table"]["seat_capacity"], 4)
        self.assertEqual(result["occupancy"]["guest_count"], 2)
        self.assertEqual(result["orders"]["subtotal_cents"], 1300)
        self.assertEqual(result["orders"]["status"], "available")

    def test_unavailable_orders_are_not_fabricated_as_empty_or_zero(self):
        table, session = fixtures()
        result = project_table_session_detail(table, session, None, orders_available=False)
        self.assertEqual(result["orders"], {
            "status": "unavailable", "items": None, "subtotal_cents": None
        })
        with self.assertRaises(ValueError):
            project_table_session_detail(table, session, [], orders_available=False)

    def test_rejects_cross_venue_or_wrong_table_session(self):
        table, session = fixtures()
        for key, value in (("venue_id", "v2"), ("table_id", "t2")):
            invalid = dict(session)
            invalid[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                project_table_session_detail(table, invalid, [])

    def test_rejects_guest_count_above_physical_capacity(self):
        table, session = fixtures()
        session["guest_count"] = 5
        with self.assertRaises(ValueError):
            project_table_session_detail(table, session, [])

    def test_rejects_boolean_capacity_revision_and_guest_count(self):
        table, session = fixtures()
        for field in ("seat_capacity",):
            invalid = dict(table)
            invalid[field] = True
            with self.subTest(field=field), self.assertRaises(ValueError):
                project_table_session_detail(invalid, session, [])
        for field in ("guest_count", "revision"):
            invalid = dict(session)
            invalid[field] = True
            with self.subTest(field=field), self.assertRaises(ValueError):
                project_table_session_detail(table, invalid, [])


if __name__ == "__main__":
    unittest.main()
