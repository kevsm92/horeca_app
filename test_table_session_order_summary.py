import unittest
from table_session_order_summary import summarize_session_orders

def line(line_id="l1", **overrides):
    row = {"line_id": line_id, "session_id": "s1", "item_name": "Soup", "quantity": 2,
           "unit_price_cents": 650, "order_state": "served", "verified": True}
    row.update(overrides)
    return row

class TableSessionOrderSummaryTests(unittest.TestCase):
    def test_aggregates_quantities_and_integer_cent_totals(self):
        result = summarize_session_orders("s1", [line(), line("l2", quantity=1)])
        self.assertEqual(result["items"], [{"item_name": "Soup", "quantity": 3, "line_total_cents": 1950}])
        self.assertEqual(result["total_cents"], 1950)
    def test_excludes_voided_lines(self):
        self.assertEqual(summarize_session_orders("s1", [line(), line("l2", order_state="voided")])["total_cents"], 1300)
    def test_rejects_cross_session_or_unverified_rows(self):
        for row in [line(session_id="other"), line(verified=False)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                summarize_session_orders("s1", [row])
    def test_rejects_duplicate_ids_and_invalid_money_or_quantity(self):
        for rows in [[line(), line()], [line(unit_price_cents=6.5)], [line(quantity=True)], [line(unit_price_cents=-1)]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                summarize_session_orders("s1", rows)
    def test_empty_session_is_zero_not_missing(self):
        self.assertEqual(summarize_session_orders("s1", []), {"session_id": "s1", "items": [], "total_cents": 0})

if __name__ == "__main__":
    unittest.main()
