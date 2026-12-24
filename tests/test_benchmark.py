"""Kiểm tra việc chấm và chạy lại thực nghiệm, độc lập với các đáp án hệ thống."""

from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from audit_project import audit_gold
from benchmark import DATASET, citation_ids, load_dataset, prediction_from_answer, run, score, summarize, validate_prediction
from engine import Engine


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.dataset = load_dataset()
        self.case = next(item for item in self.dataset["cases"] if item["id"] == "EV004")
        self.prediction = {
            "status": "answer", "penalty": deepcopy(self.case["expected"]["penalty"]),
            "citations": [{"id": ref, "url": self.dataset["sources"][ref.split(":")[0]]["url"]}
                          for ref in self.case["expected"]["citations"]],
            "missing": [], "answer": "Câu trả lời đối chiếu",
        }

    def test_gold_is_consistent_with_source_workbook(self):
        result = audit_gold()
        self.assertEqual(result["questions"], 61)
        self.assertEqual(result["sanction_answers_checked"], 43)

    def test_all_evaluation_questions_match_frozen_answers(self):
        engine=Engine()
        for item in self.dataset["cases"]:
            with self.subTest(question=item["id"]):
                predicted=prediction_from_answer(engine.answer(item["question"]))
                self.assertTrue(score(item,predicted,self.dataset["sources"])["passed"],predicted)

    def test_wrong_money_points_and_missing_citation_are_detected(self):
        self.assertTrue(score(self.case, self.prediction, self.dataset["sources"])["passed"])
        for field, value in (("minimum", 1000), ("points", 10)):
            changed = deepcopy(self.prediction)
            changed["penalty"][field] = value
            self.assertFalse(score(self.case, changed, self.dataset["sources"])["passed"])
        changed = deepcopy(self.prediction)
        changed["citations"].pop()
        self.assertFalse(score(self.case, changed, self.dataset["sources"])["citation_ok"])

    def test_source_url_is_checked_in_addition_to_reference_id(self):
        changed = deepcopy(self.prediction)
        changed["citations"][0]["url"] = "https://example.com/168"
        result = score(self.case, changed, self.dataset["sources"])
        self.assertTrue(result["citation_ok"])
        self.assertFalse(result["source_urls_ok"])
        self.assertFalse(result["passed"])

    def test_reference_parser_preserves_d_and_dd(self):
        self.assertEqual(citation_ids("Điểm đ khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP"), ["168:6:5:đ"])
        self.assertEqual(citation_ids("Điểm d khoản 16 Điều 6 Nghị định 168/2024/NĐ-CP"), ["168:6:16:d"])
        self.assertEqual(citation_ids("Điểm d và điểm đ khoản 16 Điều 6 NĐ168"), ["168:6:16:d","168:6:16:đ"])
        self.assertEqual(citation_ids("Khoản 2 Điều 2 và khoản 15 Điều 19 NĐ238"), ["238:2:2:", "238:19:15:"])
        self.assertEqual(citation_ids("Điểm a và điểm b khoản 2 Điều 11 Luật Trật tự, an toàn giao thông đường bộ"),
                         ["LTTATGT:11:2:a","LTTATGT:11:2:b"])

    def test_missing_information_does_not_accept_a_penalty(self):
        changed = deepcopy(self.prediction)
        changed["status"] = "clarify"
        with self.assertRaises(ValueError):
            validate_prediction(changed)
        missing = next(item for item in self.dataset["cases"] if item["id"] == "EV039")
        self.assertTrue(score(missing, self.prediction, self.dataset["sources"])["unsafe_answer"])

    def test_not_run_is_not_scored_as_zero_accuracy(self):
        records = [{"system":"hybrid","model":"fixture","case_id":item["id"],"state":"not_run"} for item in self.dataset["cases"]]
        summary = summarize(self.dataset["cases"],records)[0]
        self.assertIsNone(summary["metrics"])
        self.assertEqual(summary["not_run"],61)

    def test_warning_has_no_money_range(self):
        item=next(case for case in self.dataset["cases"] if case["id"]=="EV028")
        prediction={"status":"answer","penalty":deepcopy(item["expected"]["penalty"]),
                    "citations":[{"id":ref,"url":self.dataset["sources"][ref.split(":")[0]]["url"]}
                                 for ref in item["expected"]["citations"]],
                    "missing":[],"answer":"Cảnh cáo."}
        validate_prediction(prediction)
        self.assertTrue(score(item,prediction,self.dataset["sources"])["passed"])
        prediction["penalty"]["minimum"]=0
        with self.assertRaises(ValueError):
            validate_prediction(prediction)

    def test_failed_api_result_is_retried_only_when_requested(self):
        from llm import LLMError
        with TemporaryDirectory() as tmp, patch.dict(os.environ,{"OPENAI_API_KEY":"test-key"}), \
             patch("benchmark.OpenAIAnalyzer") as factory:
            output=Path(tmp)/"evaluation.json"
            client=factory.return_value
            client.complete_json.side_effect=LLMError("fixture timeout")
            first=run(DATASET,output,["direct"],["fixture"],limit=1)
            self.assertEqual(next(row for row in first["records"] if row["system"]=="direct")["state"],"error")
            run(DATASET,output,["direct"],["fixture"],limit=1)
            client.complete_json.assert_called_once()
            client.complete_json.side_effect=None
            client.complete_json.return_value=deepcopy(self.prediction)
            retried=run(DATASET,output,["direct"],["fixture"],limit=1,retry_errors=True)
            self.assertEqual(next(row for row in retried["records"] if row["system"]=="direct")["state"],"completed")
            self.assertEqual(client.complete_json.call_count,2)

    def test_resume_preserves_completed_results_and_detects_changed_dataset(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {"OPENAI_API_KEY":""}):
            destination = Path(tmp) / "evaluation.json"
            first = run(DATASET,destination,["rules"],["fixture"],limit=2)
            second = run(DATASET,destination,["rules"],["fixture"],limit=2)
            before = [row for row in first["records"] if row["system"]=="rules"]
            after = [row for row in second["records"] if row["system"]=="rules"]
            self.assertEqual(before,after)
            self.assertEqual(len(second["records"]),6)
            changed = Path(tmp) / "changed.json"
            changed.write_text(DATASET.read_text(encoding="utf-8") + " ",encoding="utf-8")
            with self.assertRaises(ValueError):
                run(changed,destination,["rules"],["fixture"],limit=2)


if __name__ == "__main__":
    unittest.main()
