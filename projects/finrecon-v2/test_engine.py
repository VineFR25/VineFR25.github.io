import tempfile
import unittest
import zipfile
import io
from pathlib import Path
from engine import reconcile,dashboard
from store import connect,create_run,advance,get_run
from report import workbook
H="reference,currency,amount\n"
class Tests(unittest.TestCase):
    def test_split(self):
        g=reconcile(H+"A,USD,100",H+"B,USD,40\nC,USD,60")
        self.assertEqual(len(g),1);self.assertEqual(g[0]["status"],"Suggested match")
    def test_ambiguity(self):
        g=reconcile(H+"A,USD,100",H+"B,USD,100\nC,USD,100")
        self.assertEqual(len(g),3);self.assertTrue(all("Ambiguous match" in x["flags"] for x in g))
    def test_currency(self):
        g=reconcile(H+"A,USD,100",H+"A,EUR,100")
        self.assertEqual(len(g),2);self.assertTrue(all("Currency conflict" in x["flags"] for x in g))
    def test_currency_conflict_not_suggested(self):
        g=reconcile(H+"A,USD,100",H+"A,EUR,100\nB,USD,100")
        self.assertEqual(len(g),3);self.assertTrue(all(x["status"]=="Missing counterpart" for x in g))
    def test_duplicate(self):
        g=reconcile(H+"A,USD,50\nA,USD,50",H+"A,USD,100")
        self.assertEqual(g[0]["status"],"Review")
    def test_sign(self):
        g=reconcile(H+"A,USD,100",H+"A,USD,-100")
        self.assertIn("Opposite signs",g[0]["flags"])
    def test_precision(self):
        g=reconcile(H+"A,USD,0.30",H+"A,USD,0.29")
        self.assertEqual(g[0]["status"],"Matched");self.assertEqual(dashboard(g)["USD"]["gross_cents"],1)
    def test_invalid(self):
        with self.assertRaises(ValueError): reconcile(H+"A,USD,1.234",H)
    def test_db_workflow_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.db";db=connect(path)
            r=create_run(db,dict(ar=H+"A,USD,100",ap=H+"A,USD,99",ar_company="ALPHA",ap_company="BETA",period="2026-11"))
            rid=r["id"];db.close();db=connect(path)
            self.assertEqual(get_run(db,rid)["groups"][0]["status"],"Amount mismatch")
            with self.assertRaises(ValueError): advance(db,rid,dict(expected_state="Pending approval",actor="Reviewer",note="Test"))
            for state in ["Open","Investigating","Pending approval","Approved"]:
                r=advance(db,rid,dict(expected_state=state,actor="Demo reviewer",note="Reviewed exception"))
            self.assertEqual(r["state"],"Closed");self.assertEqual(len(r["events"]),5)
            with zipfile.ZipFile(io.BytesIO(workbook(r))) as z:
                self.assertIsNone(z.testzip());self.assertIn("xl/worksheets/sheet4.xml",z.namelist())
            db.close()
if __name__=="__main__": unittest.main()
