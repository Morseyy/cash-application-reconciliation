import unittest
from demo import BASE, compare, reconcile, review


class ReconciliationTests(unittest.TestCase):
    def test_same_total_is_not_same_allocation(self):
        examples = compare()
        base, alt = examples["matched"], examples["misapplied"]
        self.assertEqual(base["validated_batch_cents"]["P9/USD"], 10000)
        self.assertEqual(alt["validated_batch_cents"]["P9/USD"], 10000)
        self.assertEqual(base["invoice_open_cents"]["P9/USD/INV-A"], 0)
        self.assertEqual(alt["invoice_open_cents"]["P9/USD/INV-A"], 6500)
        self.assertEqual(alt["unapplied"], [(2, "INV-B", 6500)])

    def test_independent_bank_control_and_readiness(self):
        cases = compare()
        self.assertEqual(cases["matched"]["bank_control"], "MATCH")
        self.assertTrue(cases["matched"]["ready_for_posting_review"])
        self.assertEqual(cases["misapplied"]["bank_control"], "MATCH")
        self.assertEqual(cases["misapplied"]["allocation_control"], "HOLD")
        self.assertFalse(cases["misapplied"]["ready_for_posting_review"])
        self.assertEqual(cases["missing"]["bank_control"], "MISMATCH")
        self.assertEqual(cases["missing"]["statement_minus_validated_cents"]["P9/USD"], 6500)
        self.assertEqual(cases["conflicting"]["bank_control"], "INDETERMINATE")
        self.assertEqual(cases["conflicting"]["validated_batch_cents"]["P9/USD"], 3500)
        self.assertFalse(cases["conflicting"]["ready_for_posting_review"])

    def test_invalid_numeric_duplicate_holds_in_both_orders(self):
        bad = dict(BASE[1], cents=6500.0)
        for rows in ([BASE[0], BASE[1], bad], [BASE[0], bad, BASE[1]]):
            r = review(rows, {"P9/USD": 10000})
            self.assertEqual(r["held"], [(2, "invalid_fields"), (3, "invalid_fields")])
            self.assertEqual(r["validated_batch_cents"]["P9/USD"], 3500)
            self.assertEqual(r["bank_control"], "INDETERMINATE")

    def test_missing_statement_never_passes(self):
        r = review(BASE, {})
        self.assertEqual(r["bank_control"], "INDETERMINATE")
        self.assertEqual(r["batches_without_statement_total"], ["P9/USD"])

    def test_duplicate_reversal_and_invalid_day(self):
        r = compare()["reversal_and_holds"]
        self.assertEqual(r["invoice_open_cents"]["P9/USD/INV-A"], 500)
        self.assertEqual(r["duplicate"], [3])
        self.assertEqual(r["held"], [(5, "invalid_fields")])
        self.assertEqual(r["posted"][-1], (4, "INV-A", -500))

    def test_conflicting_event_is_held_in_full(self):
        r = reconcile(BASE + [dict(BASE[1], invoice="INV-B")])
        self.assertEqual(r["held"], [(2, "conflicting_event"), (3, "conflicting_event")])
        self.assertEqual(r["validated_batch_cents"]["P9/USD"], 3500)

    def test_wrong_currency_stays_unapplied(self):
        r = reconcile([dict(BASE[0], currency="CAD")])
        self.assertEqual(r["posted"], [])
        self.assertEqual(r["unapplied"], [(1, "INV-A", 3500)])


if __name__ == "__main__":
    unittest.main()
