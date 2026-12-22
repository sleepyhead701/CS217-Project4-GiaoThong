import json
import tempfile
from pathlib import Path
from unittest import TestCase
from consistency import inspect_file, inspect, compatible
from rules import interval, flag
from engine import Engine
from benchmark import prediction_from_answer


class RuleReview(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = Engine()

    def test_shared_premise(self):
        result = inspect(self.e)
        self.assertGreater(result["comparable_pairs"], 10000)
        self.assertTrue(
            any(
                {n.split(":")[1] for n in p["versions"]} == {"GT-6-13", "GT-6-14"}
                for p in result["possible_overlap"]
            )
        )
        self.assertFalse(result["structural_issues"])
        self.assertFalse(result["temporal_issues"])

    def test_ranges(self):
        self.assertIsNone(
            compatible([interval("x", 1, 2, right=False), interval("x", 2, 4)])
        )
        self.assertEqual(
            compatible([interval("x", 1, 2), interval("x", 2, 4)])["x"],
            (2, 2, True, True),
        )
        self.assertIsNone(compatible([flag("p"), flag("p", False)]))

    def test_th3_json(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "th3.json"
            rows = [
                {"id": "1", "any_of": [["A"], ["C"]], "then": ["B", "A"]},
                {"id": "2", "if": ["B"], "then": ["D"]},
                {"id": "3", "if": ["A"], "then": ["D"]},
                {"id": "4", "if": ["D"], "then": ["A"]},
                {"id": "5", "if": ["B"], "then": ["Not D"]},
            ]
            f.write_text(json.dumps({"rules": rows}), encoding="utf8")
            result = inspect_file(f)
            self.assertIn("3", result["redundant"])
            self.assertTrue(result["cycles"] and result["conflicts"])
            self.assertTrue(result["conflict_trial"] and result["optimized"])

    def test_resolution(self):
        for crash, repeat in [
            (False, False),
            (True, False),
            (False, True),
            (True, True),
            (True, None),
            (None, True),
        ]:
            q = "Ô tô đánh võng ngày 12/10/2026"
            r = self.e.answer(q, {"tai_nan": crash, "tai_pham": repeat})
            if crash is None or repeat is None:
                self.assertEqual(r.status, "clarify")
                self.assertIn("tai_nan" if crash is None else "tai_pham", r.missing)
            elif crash and repeat:
                self.assertEqual(r.status, "no_data")
                self.assertIsNone(prediction_from_answer(r)["penalty"])
                self.assertEqual(len(r.evidence), 3)
                self.assertEqual(set(r.case_ids), {"GT-6-13", "GT-6-14"})
            else:
                self.assertEqual(r.status, "answer")
                self.assertEqual(
                    r.case_ids,
                    ("GT-6-13" if crash else "GT-6-14" if repeat else "GT-6-12",),
                )
