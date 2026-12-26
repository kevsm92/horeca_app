import unittest

from payment_receipt import Receipt, ReceiptError, ReceiptLine, format_eur, render_receipt


class ReceiptProjectionTests(unittest.TestCase):
    def make_receipt(self, **overrides):
        values = dict(
            receipt_id="mock-rec-001",
            venue_id="fictional-venue-a",
            payment_id="mock-pay-001",
            issued_at="2026-12-06T10:00:00+01:00",
            lines=(ReceiptLine("Soup", 2, 650), ReceiptLine("Water", 1, 250)),
            tip_cents=150,
        )
        values.update(overrides)
        return Receipt(**values)

    def test_integer_cent_totals_and_tip_are_explicit(self):
        receipt = self.make_receipt()
        self.assertEqual(receipt.subtotal_cents, 1550)
        self.assertEqual(receipt.total_cents, 1700)
        rendered = render_receipt(receipt)
        self.assertIn("Subtotal: €15.50", rendered)
        self.assertIn("Tip: €1.50", rendered)
        self.assertIn("Total (including tip): €17.00", rendered)

    def test_receipt_marks_simulated_not_proof_of_payment(self):
        rendered = render_receipt(self.make_receipt())
        self.assertIn("SIMULATED RECEIPT (NOT PROOF OF PAYMENT)", rendered)
        self.assertIn("No funds were collected.", rendered)

    def test_line_arithmetic_uses_integer_cents(self):
        self.assertEqual(ReceiptLine("Tea", 3, 125).total_cents, 375)
        self.assertEqual(format_eur(375), "€3.75")

    def test_rejects_bool_and_float_money_or_quantity(self):
        for kwargs in ({"quantity": True}, {"quantity": 1.5},
                       {"unit_price_cents": True}, {"unit_price_cents": 2.5}):
            values = dict(description="Tea", quantity=1, unit_price_cents=100)
            values.update(kwargs)
            with self.assertRaises(ReceiptError):
                ReceiptLine(**values)

    def test_rejects_timezone_naive_issue_time(self):
        with self.assertRaisesRegex(ReceiptError, "timezone"):
            self.make_receipt(issued_at="2026-12-06T10:00:00")

    def test_rejects_empty_lines_and_negative_tip(self):
        with self.assertRaisesRegex(ReceiptError, "at least one"):
            self.make_receipt(lines=())
        with self.assertRaisesRegex(ReceiptError, "tip_cents"):
            self.make_receipt(tip_cents=-1)

    def test_rejects_invalid_currency_format_amount(self):
        for amount in (True, 1.5, -1):
            with self.assertRaises(ReceiptError):
                format_eur(amount)

    def test_rejects_non_receipt_input(self):
        with self.assertRaises(ReceiptError):
            render_receipt(None)


if __name__ == "__main__":
    unittest.main()
