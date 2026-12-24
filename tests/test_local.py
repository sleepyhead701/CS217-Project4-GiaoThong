"""Regression tests riêng, không tối ưu bộ phân tích theo holdout."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from benchmark import DATASET, load_dataset, score
from engine import Engine
from llm import GeminiAnalyzer, LLMError


class LocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()

    def test_directed_signal(self):
        q = "Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 vì CSGT ra hiệu cho tôi qua, không gây tai nạn."
        result = self.engine.answer(q)
        self.assertEqual(result.status, "excluded")
        self.assertTrue(result.evidence)

    def test_signal_direction_needs_confirmation(self):
        q = "Ô tô vượt đèn đỏ theo hiệu lệnh của CSGT ngày 10/11/2026, không gây tai nạn."
        key = "nguoi_dieu_khien_cho_di"
        self.assertEqual(self.engine.answer(q, interpreted={key: True}).missing, (key,))
        self.assertEqual(self.engine.answer(q, {key: True}).status, "excluded")
        self.assertEqual(self.engine.answer(q, {key: False}).status, "answer")

    def test_negated_number(self):
        for phrase in ("không chạy quá tốc độ", "không vượt quá tốc độ", "chưa vượt tốc độ"):
            q = f"Tôi lái ô tô ngày 10/11/2026, {phrase} 15 km/h, không gây tai nạn."
            result = self.engine.answer(q, interpreted={"vuot_toc_do": 15})
            self.assertNotEqual(result.status, "answer")
            self.assertNotEqual(self.engine.answer(q, {"vuot_toc_do": -15}).status, "answer")
        q = "Ô tô không chạy quá tốc độ 15 km/h ngày 10/11/2026, không gây tai nạn."
        self.assertEqual(self.engine.answer(q, {"vuot_toc_do": 15}).status, "answer")

    def test_motion_conditions(self):
        for phrase, code in (("ô tô lùi xe trong hầm đường bộ", "GT-6-4-Đ"),
                             ("mô tô quay đầu xe trong hầm đường bộ", "GT-7-4-D"),
                             ("xe máy chuyên dùng lùi xe trong hầm đường bộ", "GT-8-5-A"),
                             ("xe máy chuyên dùng quay đầu xe trên đường cao tốc", "GT-8-9-Đ")):
            result = self.engine.answer(phrase + " ngày 10/11/2026, không gây tai nạn.")
            self.assertEqual((result.status, result.case_ids), ("answer", (code,)))
        for phrase in ("ô tô không lùi xe trong hầm đường bộ", "ô tô lùi xe trong hầm"):
            self.assertNotEqual(self.engine.answer(phrase + " ngày 10/11/2026, không gây tai nạn.").status, "answer")

    def test_speed_from_measurements(self):
        for item in load_dataset(DATASET.with_name("challenge.json"))["cases"]:
            if item["id"] in {"H004", "H005"}:
                self.assertEqual(self.engine.answer(item["question"]).case_ids, (item["expected"]["case_id"],))

    def test_holdout(self):
        base, new = [load_dataset(path)["cases"] for path in (DATASET, DATASET.with_name("holdout.json"))]
        self.assertFalse({r["question"] for r in base} & {r["question"] for r in new})
        self.assertTrue(all(r["split"] == "holdout" for r in new))

    def test_superfluous_follow_up(self):
        item = {"expected": {"status": "clarify", "missing": ["vehicle"], "penalty": None, "citations": []}}
        result = score(item, dict(item["expected"], missing=["vehicle", "event_date"]), {})
        self.assertTrue(result["missing_ok"])
        self.assertFalse(result["missing_exact"])

    @patch("llm.urlopen")
    def test_gemini_request(self, http):
        response = {"status": "out_of_scope", "matches": [], "facts": [], "uncertain_facts": []}
        candidate = {"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(response)}]}}
        http.return_value.__enter__.return_value.read.return_value = json.dumps({"candidates": [candidate]})
        result = GeminiAnalyzer("mock-token").analyze("Thời tiết hôm nay?", self.engine)
        self.assertEqual(result.status, "out_of_scope")
        req = http.call_args.args[0]
        self.assertTrue(req.full_url.startswith("https://generativelanguage.googleapis.com/"))
        self.assertNotIn("mock-token", req.full_url)
        self.assertIn("responseJsonSchema", json.loads(req.data)["generationConfig"])

    @patch("llm.urlopen")
    def test_gemini_errors(self, http):
        client = GeminiAnalyzer("mock-token")
        for err in (HTTPError("test", 429, "mock-token", {}, None), TimeoutError()):
            http.side_effect = err
            with self.assertRaises(LLMError) as raised:
                client.complete_json("", [], {}, "test")
            self.assertNotIn("mock-token", str(raised.exception))
