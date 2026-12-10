import unittest,tempfile
from pathlib import Path
from ledger import connect,post,reverse,close,state,trial_balance
def entry(day="2026-11-01",amount="100.00"):
    return {"date":day,"description":"Capital contribution","lines":[{"account":"1000","debit":amount,"credit":"0"},{"account":"3000","debit":"0","credit":amount}]}
class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"ledger.db";self.db=connect(self.path)
    def tearDown(self): self.db.close();self.tmp.cleanup()
    def test_balanced(self):
        post(self.db,entry());tb=trial_balance(self.db,"2026-11");self.assertEqual(sum(x["debit"] for x in tb),10000);self.assertEqual(sum(x["credit"] for x in tb),10000)
    def test_unbalanced_atomic(self):
        p=entry();p["lines"][1]["credit"]="99.99"
        with self.assertRaises(ValueError): post(self.db,p)
        self.assertEqual(state(self.db)["journals"],[])
    def test_invalid_account(self):
        p=entry();p["lines"][0]["account"]="9999"
        with self.assertRaises(ValueError): post(self.db,p)
    def test_precision_and_dates(self):
        for p in [entry(amount="0.001"),entry(day="2026-02-30"),entry(amount="0")]:
            with self.assertRaises(ValueError): post(self.db,p)
    def test_closed_period(self):
        close(self.db,"2026-11")
        with self.assertRaises(ValueError): post(self.db,entry())
    def test_reversal(self):
        jid=post(self.db,entry());reverse(self.db,jid,{"date":"2026-12-01"})
        tb=trial_balance(self.db,"2026-12");self.assertTrue(all(x["debit"]==x["credit"] for x in tb))
        with self.assertRaises(ValueError): reverse(self.db,jid,{"date":"2026-12-02"})
        self.assertEqual(sum(x["debit"] for x in trial_balance(self.db,"2026-11")),10000)
    def test_persistence(self):
        post(self.db,entry());self.db.close();self.db=connect(self.path);self.assertEqual(len(state(self.db)["journals"]),1)
    def test_multiline(self):
        p=entry();p["lines"]=[{"account":"1000","debit":"60","credit":"0"},{"account":"1200","debit":"40","credit":"0"},{"account":"3000","debit":"0","credit":"100"}];post(self.db,p);self.assertEqual(len(state(self.db)["journals"][0]["lines"]),3)
if __name__=="__main__": unittest.main()
