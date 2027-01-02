import unittest
from table_session_order_summary import summarize_session_orders, MAX_SQLITE_INTEGER


def line(line_id="l1", quantity=1, price=100):
    return {"line_id": line_id, "session_id": "s1", "item_name": "Soup",
            "quantity": quantity, "unit_price_cents": price,
            "order_state": "served", "verified": True}


class TableSessionOrderSummaryTests(unittest.TestCase):
    def test_exact_integer_cent_total(self):
        result = summarize_session_orders("s1", [line(quantity=2, price=650)])
        self.assertEqual(result["total_cents"], 1300)

    def test_rejects_line_total_overflow_before_database_write(self):
        with self.assertRaisesRegex(ValueError, "line total"):
            summarize_session_orders("s1", [line(quantity=2, price=MAX_SQLITE_INTEGER)])

    def test_rejects_aggregate_total_overflow(self):
        rows = [line("l1", price=MAX_SQLITE_INTEGER), line("l2", price=1)]
        with self.assertRaisesRegex(ValueError, "item total"):
            summarize_session_orders("s1", rows)

    def test_rejects_aggregate_quantity_overflow(self):
        rows = [line("l1", quantity=MAX_SQLITE_INTEGER, price=0), line("l2", quantity=1, price=0)]
        with self.assertRaisesRegex(ValueError, "aggregated quantity"):
            summarize_session_orders("s1", rows)

    def test_rejects_price_outside_sqlite_integer_range(self):
        with self.assertRaisesRegex(ValueError, "unit_price_cents"):
            summarize_session_orders("s1", [line(price=MAX_SQLITE_INTEGER + 1)])


if __name__ == "__main__":
    unittest.main()
