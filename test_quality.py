import json,tempfile,unittest
from pathlib import Path
from datetime import datetime
from quality import run_gate,ROOT,audit
NOW=datetime.fromisoformat("2026-12-15T12:00:00+00:00")
class QualityTest(unittest.TestCase):
    def test_failure_never_publishes(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)
            good=run_gate(ROOT/"good.csv",target,NOW)
            self.assertTrue(good["passed"])
            pointer=(target/"latest.json").read_bytes()
            bad=run_gate(ROOT/"bad.csv",target,NOW)
            self.assertFalse(bad["passed"])
            self.assertIn("freshness SLA failed",bad["errors"])
            self.assertEqual(pointer,(target/"latest.json").read_bytes())
            self.assertEqual(len(list((target/"audits").glob("*.json"))),2)
            self.assertEqual(len(list((target/"snapshots").glob("*.csv"))),1)
    def test_required_schema(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.csv";p.write_text("event_id,amount_usd\nE1,1\n")
            self.assertFalse(audit(p,NOW)["passed"])

    def test_short_csv_row(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"short.csv";p.write_text("event_id,event_time,account_id,amount_usd\nX1\n")
            self.assertFalse(audit(p,NOW)["passed"])
