"""Offline-only regression checks for the two versioned datasets."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from frozen_fixture import frozen_dataset
import run_it100_v11 as it
import score_realworld as rw


class VersionTests(unittest.TestCase):
    def test_only_questions_changed(self):
        new = frozen_dataset()
        old = it.read(it.OLD)
        self.assertEqual(len(new["cases"]), 100)
        changes = set()
        for x,y in zip(old["cases"], new["cases"]):
            if x["question"] != y["question"]:
                changes.add(x["id"])
            self.assertEqual(x, dict(y,question=x["question"]))
        self.assertEqual(changes,it.EXPECTED)
        self.assertNotEqual(it.digest(it.OLD),it.digest(it.NEW))

    def test_baseline_runner_still_rejects_changed_sources(self):
        with self.assertRaisesRegex(ValueError, "File khác bản đóng băng"):
            it.verify()

    def test_refuse_wrong_revision(self):
        with self.assertRaises(ValueError):
            it.revised(it.read(it.OLD),it.read(it.CHANGES)[:-1])


class RubricTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold=rw.labels()

    def one(self, **data):
        x=dict(id="RW01",status="no_data",response="Chưa có dữ liệu.")
        x.update(data)
        return x

    def test_baseline(self):
        actual=rw.summary(rw.evaluate(self.gold,rw.predictions(rw.BASE)))
        self.assertEqual(actual["statuses"],{"clarify":18,"no_data":32})
        self.assertEqual(actual["retrieval"]["hits"],12)
        self.assertEqual(actual["retrieval"]["full"],11)
        self.assertEqual(actual["retrieval"]["logged"],33)

    def test_duplicate_unknown_or_malformed(self):
        for rows in ([self.one(),self.one()],[self.one(id="IT001")],
                     [self.one(candidate_ids="ID")],[self.one(question="câu khác")],
                     [self.one(response="")]):
            with self.assertRaises(ValueError):
                rw.evaluate(self.gold,rows)

    def test_missing_empty_and_error(self):
        rows=rw.evaluate(self.gold,[self.one(),self.one(id="RW02",candidate_ids=[]),
                         {"id":"RW03","state":"error"},self.one(id="RW34",candidate_ids=[])])
        stats=rw.summary(rows)
        self.assertIsNone(rows[0]["hit"])
        self.assertFalse(rows[1]["hit"])
        self.assertIsNone(rows[33]["hit"])
        self.assertEqual(stats["states"],{"not_run":46,"error":1,"completed":3})
        self.assertEqual(stats["retrieval"]["logged"],1)
        self.assertIsNone(stats["review"]["handling"]["rate"])

    def test_multi(self):
        rows=rw.evaluate(self.gold,[self.one(id="RW11",candidate_ids=["OT01","OT01","XM01"])])
        self.assertAlmostEqual(rows[10]["recall"],1/3)
        self.assertFalse(rows[10]["full"])
        self.assertTrue(rows[10]["hit"])

    def test_grades_bound_to_response(self):
        rows=rw.evaluate(self.gold,[self.one()])
        vote=dict(id="RW01",review_hash=rows[0]["review_hash"],intent="1",handling="0",grounding="NA",note="x")
        rw.review(rows,[vote])
        grades=rw.summary(rows)["review"]
        self.assertEqual(grades["intent"]["rate"],1)
        self.assertEqual(grades["handling"]["rate"],0)
        self.assertIsNone(grades["grounding"]["rate"])
        for bad in [dict(vote,review_hash="x"),dict(vote,handling="2"),dict(vote,note="")]:
            with self.assertRaises(ValueError):
                rw.review(rows,[bad])
        with self.assertRaises(ValueError):
            rw.review(rw.evaluate(self.gold,[self.one(response="khác")]),[vote])

    def test_checkpoint_import(self):
        import json
        with TemporaryDirectory() as tmp:
            file=Path(tmp)/"input.json"
            records=[dict(system=sys,model="abc",case_id="RW01",state="completed",
                       prediction=dict(status="answer",answer="kết luận")) for sys in ("direct","hybrid")]
            file.write_text(json.dumps({"records":records}),encoding="utf8")
            with self.assertRaises(ValueError):
                rw.predictions(file)
            rows=rw.evaluate(self.gold,rw.predictions(file,"direct","abc"))
            self.assertIn("no_structured_citation",rows[0]["flags"])
            self.assertIsNone(rows[0]["hit"])
            rw.export(Path(tmp),self.gold,rows)
            with (Path(tmp)/"review.csv").open(encoding="utf-8-sig",newline="") as f:
                rw.review(rows,csv.DictReader(f))
