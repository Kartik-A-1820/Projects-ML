import csv
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from feature_replay import Event, Observation, Replay, benchmark, build_files, demo_csv, evaluate

class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.db=Replay(":memory:")
        self.addCleanup(self.db.close)
    def pick(self,t,ttl=30,naive=False,vendor="x"):
        return next(self.db.build([Observation("o",vendor,t,t+1,0)],ttl,naive))[1]
    def test_both_cutoffs_and_inclusive_boundary(self):
        self.db.ingest([Event("older","x",80,80,1,0),Event("late","x",95,105,1,1),
                        Event("future","x",110,90,1,1)])
        self.assertEqual(self.pick(100)[0],"older")
        self.assertEqual(self.pick(100,naive=True)[0],"late")
        self.assertEqual(self.pick(105)[0],"late")
        self.assertEqual(self.pick(110)[0],"future")
    def test_ttl_vendor_and_no_match(self):
        self.db.ingest([Event("e","x",10,10,1,0)])
        self.assertEqual(self.pick(40)[0],"e")
        self.assertIsNone(self.pick(41))
        self.assertIsNone(self.pick(20,vendor="other"))
    def test_revision_tie_tombstone_and_no_resurrection(self):
        self.db.ingest([Event("on","x",7,8,1,1),Event("old","x",6,6,1,0),
                        Event("tomb","x",7,8,2,None),Event("restore","x",7,9,3,0)])
        self.assertEqual(self.pick(8)[0],"tomb")
        self.assertIsNone(self.pick(8)[-1])
        self.assertEqual(self.pick(9)[0],"restore")
    def test_idempotence_conflict_and_atomic_failure(self):
        a=Event("e","x",10,10,1,0)
        self.db.ingest([a,a])
        with self.assertRaises(ValueError):
            self.db.ingest([Event("transient","x",11,11,1,0),Event("e","x",10,10,1,1)])
        self.assertEqual(self.pick(20)[0],"e")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.ingest([Event("conflict","x",10,10,1,0)])
    def test_older_backfill_cannot_override_a_newer_effective_signal(self):
        self.db.ingest([Event("new","x",10,10,1,1),Event("backfill","x",9,11,2,0)])
        self.assertEqual(self.pick(12)[0],"new")

    def test_label_maturity(self):
        rows=[(Observation("1","x",2,3,0),None),(Observation("2","x",4,8,1),None),
              (Observation("3","x",7,8,1),None)]
        self.assertEqual(evaluate(rows,6)["train"],1)
    def test_deterministic_output_and_no_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            demo_csv(p/"in",3,10,41)
            build_files(p/"in",p/"a",30); build_files(p/"in",p/"b",30)
            self.assertEqual((p/"a/features.csv").read_bytes(),(p/"b/features.csv").read_bytes())
            self.assertEqual(json.loads((p/"a/manifest.json").read_text())["rows"],30)
            with (p/"a/features.csv").open() as f:
                self.assertNotIn("label",next(csv.reader(f)))
    def test_synthetic_oracle(self):
        metrics=benchmark(10,20,41,30)
        self.assertEqual(metrics["oracle_matches"],200)
        self.assertEqual(metrics["safe_unavailable"],0)
        self.assertGreater(metrics["naive_unavailable"],0)
if __name__=="__main__": unittest.main()
