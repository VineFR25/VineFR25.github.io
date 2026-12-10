import unittest
from pathlib import Path
from reconcile import reconcile

HERE = Path(__file__).resolve().parent
HEADER = "reference,currency,amount\n"

class ReconcileTests(unittest.TestCase):
    def test_sample(self):
        ar = (HERE / "sample_ar.csv").read_text()
        ap = (HERE / "sample_ap.csv").read_text()
        rows = reconcile(ar, ap, "0.01")
        self.assertEqual(len(rows), 7)
        by_ref = {r["reference"]: r for r in rows}
        self.assertEqual(by_ref["IC-001"]["status"], "Matched")
        self.assertEqual(by_ref["IC-002"]["difference_cents"], 20000)
        self.assertEqual(by_ref["IC-003"]["status"], "Missing counterpart")
        self.assertEqual(by_ref["IC-004"]["status"], "Review duplicates")
        self.assertEqual(by_ref["IC-005"]["difference_cents"], -300000)
        self.assertEqual(by_ref["IC-007"]["status"], "Matched")
        self.assertEqual(by_ref["IC-007"]["difference_cents"], 1)

    def test_currency_isolation(self):
        rows = reconcile(HEADER + "A,USD,10", HEADER + "A,EUR,10")
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r["status"] == "Missing counterpart" for r in rows))

    def test_exact_decimal(self):
        rows = reconcile(HEADER + "A,USD,0.10\nA,USD,0.20", HEADER + "A,USD,0.30")
        self.assertEqual(rows[0]["difference_cents"], 0)
        self.assertEqual(rows[0]["status"], "Review duplicates")

    def test_negative_and_zero(self):
        rows = reconcile(HEADER + "A,USD,-10.50\nB,USD,0", HEADER + "A,USD,-10.50")
        self.assertEqual(rows[0]["status"], "Matched")
        self.assertEqual(rows[1]["status"], "Missing counterpart")

    def test_invalid_amount(self):
        with self.assertRaises(ValueError):
            reconcile(HEADER + "A,USD,1.234", HEADER)

    def test_negative_tolerance(self):
        with self.assertRaises(ValueError):
            reconcile(HEADER, HEADER, "-0.01")

    def test_normalization(self):
        rows = reconcile(HEADER + " a ,usd,10", HEADER + "A,USD,10")
        self.assertEqual(rows[0]["status"], "Matched")

if __name__ == "__main__":
    unittest.main()
