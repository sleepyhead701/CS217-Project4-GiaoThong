"""Behavioral checks for readings and the scope of unit uncertainty, offline."""
from datetime import date
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from engine import Engine, extract
from llm import Analysis, answer_from_analysis


class MeasurementTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()

    def assert_neutral(self, answer):
        self.assertEqual(answer.status, "clarify")
        self.assertIn("đại lượng", answer.text)
        self.assertIn("đơn vị", answer.text)
        self.assertFalse(answer.case_ids)
        self.assertFalse(answer.evidence)
        self.assertFalse(answer.missing)

    def test_untyped_readings_do_not_retrieve_an_offence(self):
        for text in (
            "Tôi lái ô tô được đo 0,25 nhưng chưa rõ đơn vị ngày 10/11/2026.",
            "Đi xe đạp, máy đo báo 9.8. Hỏi mức phạt?",
            "Toi lai xe may, ket qua do la 37 nhung khong nho don vi.",
            "Tôi có chỉ số 0,61, đơn vị thì không rõ.",
            "Ngày 09/09/2026 đi xe tải, CSGT đo 15. Phạt bao nhiêu?",
            "Xe tôi có máy đo hiển thị 0,48. Như vậy có vi phạm không?",
        ):
            with self.subTest(text=text), patch.object(self.engine, "semantic_search") as search:
                self.assertEqual(self.engine.candidates(text), {})
                self.assert_neutral(self.engine.answer(text))
                search.assert_not_called()

    def test_uncertainty_is_local(self):
        for cue in ("chưa rõ đơn vị", "không nhớ đơn vị", "đơn vị chưa rõ"):
            with self.subTest(cue=cue):
                q = f"Tôi lái ô tô, đo được 31 nhưng {cue} ngày 14/09/2026."
                self.assertEqual(extract(q)["event_date"], date(2026, 9, 14))
        self.assertIsNone(extract("Tôi đo được 9, chưa rõ đơn vị và không chắc ngày 14/09/2026.")["event_date"])
        self.assertIsNone(extract("Kết quả đo 32, không rõ đơn vị, ngày 31/02/2026.")["event_date"])

    def test_unsupported_llm_proposal_does_not_set_the_topic(self):
        q = "Tôi lái ô tô, máy đo báo 12, chưa biết đơn vị."
        self.assert_neutral(self.engine.answer(q, candidate_ids=("OT06",), interpreted={"vi_pham_den": True}))
        for status in ("matched", "out_of_scope"):
            a = Analysis(q, "offline", status, ("OT06",), {}, {}, ("event_date",))
            self.assert_neutral(answer_from_analysis(self.engine, a))

    def test_known_quantity_still_accepts_typed_followup(self):
        q = "Tôi lái ô tô đo nồng độ cồn 0,19, không rõ đơn vị ngày 21/08/2026."
        a = self.engine.answer(q)
        self.assertEqual(set(a.missing), {"con_khi", "con_mau"})
        b = self.engine.answer(q, {"con_khi": "0,19"})
        self.assertEqual(b.status, "answer")
        self.assertTrue(b.evidence)

    def test_a_unit_without_a_subject_is_not_an_offence(self):
        for reading in ("8 tấn", "75 kg", "130 cm"):
            a = self.engine.answer(f"Tôi lái ô tô được đo {reading} ngày 14/08/2026.")
            self.assertEqual(a.status, "clarify")
            self.assertFalse(a.case_ids)

    def test_hybrid_must_not_invent_a_unit(self):
        q = "Ngày 14/10/2026 tôi lái ô tô, nồng độ cồn đo được 0,38."
        a = self.engine.answer(q, interpreted={"con_khi": 0.38})
        self.assertEqual(a.status, "clarify")
        self.assertEqual(set(a.missing), {"con_khi", "con_mau"})

    def test_disputed_unit_cannot_trigger_a_sanction(self):
        for q in (
            "Ngày 12/09/2026 tôi lái ô tô được đo 0,34 mg/l nhưng không chắc đơn vị.",
            "Tôi lái ô tô, đo được 0,23 mg/l hoặc 0,23 mg/100 ml ngày 11/09/2026.",
            "Tôi lái ô tô chạy 78 km/h, giới hạn 60 km/h, không gây tai nạn, chưa rõ đơn vị ngày 15/06/2026.",
        ):
            with self.subTest(q=q):
                a = self.engine.answer(q)
                self.assertEqual(a.status, "clarify")
                self.assertIn("đơn vị", a.text)
                self.assertFalse(a.evidence)

    def test_explicit_units_and_numeric_context(self):
        q = "Ngày 16/09/2026 tôi lái ô tô được đo "
        for tail, code in (
            ("0,21 mg/l khí thở.", "GT-6-6-C"),
            ("35 mg/100 ml máu.", "GT-6-6-C"),
            ("80 km/h, giới hạn 65 km/h, không gây tai nạn.", "OT05"),
        ):
            with self.subTest(tail=tail):
                a = self.engine.answer(q + tail)
                self.assertEqual((a.status, a.case_ids), ("answer", (code,)))
        a = self.engine.answer(q + "tốc độ 72 km/h.")
        self.assertEqual(set(a.missing), {"speed_min", "speed_max"})
        a = self.engine.answer("Tôi lái ô tô vượt đèn đỏ ngày 16/09/2026, không gây tai nạn.")
        self.assertEqual((a.status, a.case_ids), ("answer", ("OT06",)))

    def test_streamlit_asks_for_context_before_dispatch(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=60).run()
        for mode in ("Mẫu câu + cơ sở tri thức", "LLM + cơ sở tri thức"):
            with self.subTest(mode=mode), patch("llm.OpenAIAnalyzer.analyze") as analyze:
                app.selectbox(key="analysis_mode").select(mode).run()
                app.text_area[0].set_value("Tôi lái ô tô được đo 0,25 nhưng chưa rõ đơn vị ngày 10/11/2026.")
                next(b for b in app.button if b.label == "Tra cứu").click().run()
                self.assertFalse(app.exception)
                self.assertTrue(any("đại lượng" in m.value and "đơn vị" in m.value for m in app.markdown))
                self.assertFalse(any(b.label == "Xem kết quả" for b in app.button))
                analyze.assert_not_called()
