"""Regression checks for the V3 entry point and published, offline evaluation."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from benchmark_300.verify_v3 import predictions, rescore
from traffic_view import SPEED_FIELDS

APP = Path(__file__).resolve().parents[1] / "app.py"


class DemoV3(unittest.TestCase):
    def submit(self, app, question):
        app.text_area[0].set_value(question)
        next(b for b in app.button if b.label == "Tra cứu").click().run()
        self.assertFalse(app.exception)
        return " ".join(m.value for m in app.tabs[0].get("markdown"))

    def test_offline_default_and_evidence(self):
        with patch("llm.urlopen", side_effect=AssertionError("Unexpected HTTP request")), \
                patch("kaggle_demo.analyze_kaggle", side_effect=AssertionError("Unexpected proxy request")):
            app = AppTest.from_file(str(APP), default_timeout=60).run()
            self.assertEqual(app.selectbox(key="analysis_mode").value, "Mẫu câu + cơ sở tri thức")
            answer = self.submit(app, "Tôi lái ô tô lùi xe trên đường một chiều, không gây tai nạn.")
            self.assertIn("GT-6-4-E", answer)
            self.assertIn("Căn cứ áp dụng", answer)
            question = "Tôi chạy xe trên cao tốc với tốc độ 60km/h thì tôi có bị phạt không?"
            result = self.submit(app, question)
            self.assertNotIn("result-card", result)
            self.assertNotIn("OT05", result)
            labels = {field.label for field in app.number_input}
            self.assertTrue({SPEED_FIELDS["speed_min"], SPEED_FIELDS["speed_max"]} <= labels)
            answer = self.submit(app, "Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn.")
            self.assertIn("OT06", answer)
            self.assertIn("Căn cứ áp dụng", answer)


class OfflineScoring(unittest.TestCase):
    def test_published_scores(self):
        scores = rescore()
        for name, passed in (("rules", 144), ("hybrid_gpt", 130), ("hybrid_gemini", 236)):
            data = scores[name]
            self.assertEqual(data["passed"], passed)
            self.assertEqual(sum(total for _, total in data["groups"].values()), 300)

    def test_invalid_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "predictions.jsonl"
            for rows in ['{"id":"A"}', '{"id":"A"}\n{"id":"A"}', '{"id":"A"}\n{"id":"C"}']:
                path.write_text(rows, encoding="utf-8")
                with self.assertRaises(ValueError):
                    predictions(path, {"A", "B"})
