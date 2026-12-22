import csv
from copy import deepcopy
from unittest import TestCase
import review_rw50 as runner


class ReviewTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold, cls.rows = runner.load_rows(runner.DEFAULT)
        with runner.GRADES.open(encoding="utf-8-sig", newline="") as f:
            cls.notes = list(csv.DictReader(f))

    def test_all_graded(self):
        rows = deepcopy(self.rows)
        runner.complete_review(rows, self.notes)
        stats = runner.rw.summary(rows)
        self.assertEqual(stats["retrieval"]["logged"], 33)
        self.assertEqual(stats["review"]["handling"]["judged"], 50)
        self.assertIsNone(stats["review"]["grounding"]["rate"])

    def test_stale_missing_duplicate_grade(self):
        for votes in (
            self.notes[:-1],
            self.notes + [self.notes[0]],
            [dict(self.notes[0], review_hash="x"), *self.notes[1:]],
            [dict(self.notes[0], handling=""), *self.notes[1:]],
        ):
            with self.assertRaises(ValueError):
                runner.complete_review(deepcopy(self.rows), votes)

    def test_candidate_trace_unavailable(self):
        pred = runner.rw.predictions(runner.DEFAULT)
        known = set(runner.read_workbook(runner.WORKBOOK)[0])
        for x in pred:
            x.pop("candidate_ids", None)
        self.assertIsNone(
            runner.rw.summary(runner.check_rows(self.gold, pred, known))["retrieval"][
                "hit_rate"
            ]
        )
        for invalid in [
            pred[:-1],
            pred + [pred[0]],
            [dict(pred[0], candidate_ids=["INVALID"]), *pred[1:]],
        ]:
            with self.assertRaises(ValueError):
                runner.check_rows(self.gold, invalid, known)

    def test_answer_without_citations(self):
        pred = runner.rw.predictions(runner.DEFAULT)
        pred[0].update(status="answer", penalty={"kind": "fine"})
        rows = runner.check_rows(
            self.gold, pred, set(runner.read_workbook(runner.WORKBOOK)[0])
        )
        for grade in ("na", "1"):
            with self.assertRaises(ValueError):
                runner.complete_review(
                    deepcopy(rows),
                    [
                        dict(
                            self.notes[0],
                            review_hash=rows[0]["review_hash"],
                            grounding=grade,
                        ),
                        *self.notes[1:],
                    ],
                )
