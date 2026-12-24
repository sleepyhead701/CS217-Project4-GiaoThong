"""Kiểm thử hợp đồng API và suy diễn sau khi nhận dữ kiện từ LLM."""

from copy import deepcopy
from datetime import date
from io import BytesIO
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from engine import Engine
from knowledge import clause_label
from llm import LLMError, OpenAIAnalyzer, answer_from_analysis, validate_analysis


def payload(query, code="OT06", facts=None, *, status="single", uncertain=()):
    return {
        "status": status,
        "matches": [{"case_id": code, "quote": query}] if code else [],
        "facts": [{"key": key, "value": value, "quote": query} for key, value in (facts or {}).items()],
        "uncertain_facts": list(uncertain),
    }


def response(document, *, status="completed"):
    return BytesIO(json.dumps({
        "status": status,
        "output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(document)}]}],
    }).encode("utf-8"))


SIGNAL_QUERY = (
    "Hôm 10/11/2026 tôi lái xế hộp, cột đèn bắt dừng mà tôi vẫn chạy qua ngã tư; chẳng có tai nạn nào."
)
SIGNAL_FACTS = {
    "vehicle": "oto", "event_date": "2026-11-10", "vi_pham_den": True, "tai_nan": False,
}


class LLMTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()

    def interpret(self, query, code="OT06", facts=None, **kwargs):
        return validate_analysis(payload(query, code, facts, **kwargs), query, self.engine, "fixture")

    def assert_sanction(self, answer, money, references):
        self.assertEqual(answer.status, "answer", answer.text)
        self.assertIn(money, answer.text)
        self.assertEqual({ref.text: ref.url for ref in answer.evidence}, {
            clause_label(ref): self.engine.urls[ref.rsplit(" ", 1)[-1]]
            for ref in references.split("\n")
        })

    def test_api_contract_and_semantic_route(self):
        document = payload(SIGNAL_QUERY, facts=SIGNAL_FACTS)
        with patch("llm.urlopen", return_value=response(document)) as request:
            analysis = OpenAIAnalyzer("test-key", "test-model").analyze(SIGNAL_QUERY, self.engine)
        body = json.loads(request.call_args.args[0].data)
        self.assertEqual(request.call_args.args[0].full_url, "https://api.openai.com/v1/responses")
        self.assertFalse(body["store"])
        self.assertTrue(body["text"]["format"]["strict"])
        self.assertEqual(body["text"]["format"]["type"], "json_schema")
        self.assertEqual(body["input"][-1], {"role": "user", "content": SIGNAL_QUERY})
        catalog = json.loads(body["input"][0]["content"])["catalog"]
        self.assertEqual({item["case_id"] for item in catalog}, set(self.engine.cases))
        self.assertTrue(all(set(item) == {"case_id", "label", "vehicle"} for item in catalog))
        self.assert_sanction(
            answer_from_analysis(self.engine, analysis), "18.000.000 đến 20.000.000",
            "Điểm b khoản 9 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168",
        )

    def test_model_cannot_choose_a_speed_penalty_band(self):
        for actual, expected, refs in (
            ("80", "4.000.000 đến 6.000.000", "Điểm đ khoản 5 Điều 6 NĐ168\nĐiểm a khoản 16 Điều 6 NĐ168"),
            ("80.01", "6.000.000 đến 8.000.000", "Điểm a khoản 6 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168"),
        ):
            with self.subTest(actual=actual):
                query = f"Ngày 10/11/2026 tôi lái xế hộp, đồng hồ chỉ {actual} km/h, biển cho phép 60 km/h. Chẳng có tai nạn."
                analysis = self.interpret(query, "GT-6-7-A", {
                    "vehicle": "oto", "event_date": "2026-11-10", "tai_nan": False,
                    "toc_do_thuc_te": actual, "toc_do_gioi_han": "60",
                })
                self.assert_sanction(answer_from_analysis(self.engine, analysis), expected, refs)

    def test_model_cannot_choose_an_alcohol_penalty_band(self):
        for reading, expected, refs in (
            ("0,25", "6.000.000 đến 8.000.000", "Điểm c khoản 6 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168"),
            ("0,251", "18.000.000 đến 20.000.000", "Điểm a khoản 9 Điều 6 NĐ168\nĐiểm d khoản 16 Điều 6 NĐ168"),
            ("0,401", "30.000.000 đến 40.000.000", "Điểm a khoản 11 Điều 6 NĐ168\nĐiểm c khoản 15 Điều 6 NĐ168"),
        ):
            with self.subTest(reading=reading):
                query = f"Tôi cầm lái xế hộp, số đo khí thở {reading} mg/L ngày 10/11/2026."
                analysis = self.interpret(query, "GT-6-11-A", {
                    "vehicle": "oto", "event_date": "2026-11-10", "con_khi": reading, "lai_xe_tren_duong": True,
                })
                self.assert_sanction(answer_from_analysis(self.engine, analysis), expected, refs)

    def test_children_before_and_on_amendment_date(self):
        for day, iso, expected, refs in (
            ("14/08/2026", "2026-08-14", "800.000 đến 1.000.000", "Điểm m khoản 3 Điều 6 NĐ168"),
            ("15/08/2026", "2026-08-15", "Cảnh cáo.", "Khoản 1a Điều 6 NĐ168\nKhoản 1 Điều 2 NĐ238"),
        ):
            with self.subTest(day=day):
                query = f"Ngày {day} tôi cầm lái xế hộp nhà mình, chở con tám tuổi cao một mét hai mươi ở phía sau, thiếu ghế an toàn."
                analysis = self.interpret(query, "OT04", {
                    "vehicle": "oto", "event_date": iso, "tuoi_tre": "8", "chieu_cao": "1.20",
                    "cung_hang": False, "thieu_thiet_bi": True, "kinh_doanh": False,
                })
                self.assert_sanction(answer_from_analysis(self.engine, analysis), expected, refs)

    def test_history_before_and_on_2025_boundary(self):
        for day, iso, expected, refs in (
            ("31/12/2024", "2024-12-31", "4.000.000 đến 6.000.000",
             "Điểm a khoản 5 Điều 5 NĐ100\nĐiểm đ khoản 34 Điều 2 NĐ123\nĐiểm b khoản 11 Điều 5 NĐ100"),
            ("01/01/2025", "2025-01-01", "18.000.000 đến 20.000.000",
             "Điểm b khoản 9 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168"),
        ):
            with self.subTest(day=day):
                query = f"Hôm {day} tôi cầm lái xế hộp, cột đèn bắt dừng mà tôi vẫn đi qua. Chẳng có tai nạn."
                analysis = self.interpret(query, facts=SIGNAL_FACTS | {"event_date": iso})
                self.assert_sanction(answer_from_analysis(self.engine, analysis), expected, refs)

    def test_missing_facts_and_manual_followup(self):
        query = "Tôi vượt đèn đỏ bị phạt bao nhiêu?"
        analysis = self.interpret(query, facts={"vi_pham_den": True})
        first = answer_from_analysis(self.engine, analysis)
        self.assertEqual(first.status, "clarify")
        self.assertEqual(set(first.missing), {"vehicle", "event_date", "tai_nan"})
        result = answer_from_analysis(self.engine, analysis, {
            "vehicle": "oto", "event_date": date(2026, 11, 10), "tai_nan": False,
        })
        self.assert_sanction(result, "18.000.000 đến 20.000.000",
                             "Điểm b khoản 9 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168")

    def test_ambiguous_motorbike_is_not_assigned_a_subtype(self):
        query = "Ngày 10/11/2026 tôi đi xe máy vượt đèn đỏ, không gây tai nạn."
        analysis = self.interpret(query, "GT-7-7-C", SIGNAL_FACTS | {"vehicle": "moto"})
        result = answer_from_analysis(self.engine, analysis)
        self.assertEqual(result.status, "clarify")
        self.assertIn("vehicle", result.missing)
        self.assertEqual(set(result.vehicle_options), {"moto", "ganmay"})

    def test_conflict_with_negation_requires_confirmation(self):
        query = "Tôi lái ô tô không vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn."
        analysis = self.interpret(query, facts=SIGNAL_FACTS)
        answer = answer_from_analysis(self.engine, analysis)
        self.assertEqual((answer.status, answer.missing), ("clarify", ("vi_pham_den",)))
        self.assertEqual(answer_from_analysis(self.engine, analysis, {"vi_pham_den": False}).status, "no_data")

    def test_ambiguous_crash_does_not_become_no_crash(self):
        query = "Ngày 10/11/2026 tôi lái ô tô vượt đèn đỏ, không ai bị thương."
        analysis = self.interpret(query, facts={
            "vehicle": "oto", "event_date": "2026-11-10", "vi_pham_den": True,
        }, uncertain=("tai_nan",))
        result = answer_from_analysis(self.engine, analysis)
        self.assertEqual((result.status, result.missing), ("clarify", ("tai_nan",)))
        mistaken = self.interpret(query, facts=SIGNAL_FACTS)
        self.assertEqual(answer_from_analysis(self.engine, mistaken).status, "clarify")

    def test_model_cannot_turn_a_notice_date_into_the_event_date(self):
        query = "Ngày 02/01/2025 tôi nhận thông báo ô tô vượt đèn đỏ. Không gây tai nạn."
        analysis = self.interpret(query, facts=SIGNAL_FACTS | {"event_date": "2025-01-02"})
        result = answer_from_analysis(self.engine, analysis)
        self.assertEqual(result.status, "clarify")
        self.assertIn("event_date", result.missing)

    def test_underage_person_is_not_confused_with_child_passenger(self):
        query = "Hôm 10/11/2026 tôi mười bảy tuổi, cầm lái xế hộp vượt đèn đỏ. Chẳng có tai nạn."
        analysis = self.interpret(query, facts=SIGNAL_FACTS | {"tuoi_chu_the": "17"})
        self.assertEqual(answer_from_analysis(self.engine, analysis).status, "no_data")

    def test_dynamic_confirmation_cannot_be_supplied_by_model(self):
        document = payload(SIGNAL_QUERY, facts={"confirm:GT-13-8-A:1": True})
        with self.assertRaises(LLMError):
            validate_analysis(document, SIGNAL_QUERY, self.engine, "fixture")

    def test_invalid_or_hallucinated_output_is_rejected(self):
        original = payload(SIGNAL_QUERY, facts=SIGNAL_FACTS)
        mutations = (
            lambda data: data.update(fine=100000),
            lambda data: data["matches"][0].update(case_id="LAW-INVENTED"),
            lambda data: data["facts"][0].update(quote="Tôi đang lái xe mô tô"),
            lambda data: data["facts"].append(deepcopy(data["facts"][0])),
            lambda data: data["facts"][1].update(value="2026-11-11"),
            lambda data: data["facts"][2].update(value="true"),
            lambda data: data["facts"].append({"key": "con_khi", "value": "NaN", "quote": SIGNAL_QUERY}),
        )
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                data = deepcopy(original)
                mutate(data)
                with self.assertRaises(LLMError):
                    validate_analysis(data, SIGNAL_QUERY, self.engine, "fixture")

    def test_relative_date_requires_user_to_supply_an_absolute_date(self):
        query = "Hôm qua tôi cầm lái xế hộp vượt đèn đỏ, chẳng có tai nạn."
        analysis = self.interpret(query, facts={
            "vehicle": "oto", "vi_pham_den": True, "tai_nan": False,
        }, uncertain=("event_date",))
        self.assertIn("event_date", answer_from_analysis(self.engine, analysis).missing)

    def test_multiple_acts_and_out_of_scope(self):
        for status, expected in (("multiple", "clarify"), ("out_of_scope", "no_data")):
            with self.subTest(status=status):
                query = "Tôi đi tàu hỏa không mua vé" if status == "out_of_scope" else "Tôi vượt đèn đỏ và lái xe khi say."
                analysis = self.interpret(query, None if status == "out_of_scope" else "OT06", status=status)
                answer = answer_from_analysis(self.engine, analysis)
                self.assertEqual(answer.status, expected)
                self.assertFalse(answer.evidence)

    def test_incomplete_refusal_and_http_errors_are_not_answers(self):
        document = payload(SIGNAL_QUERY, facts=SIGNAL_FACTS)
        failures = (
            response(document, status="incomplete"),
            BytesIO(b'{"status":"completed","output":[{"type":"message","content":[{"type":"refusal"}]}]}'),
            BytesIO(b'{"status":"completed","output":'),
        )
        for item in failures:
            with self.subTest(response=item), patch("llm.urlopen", return_value=item):
                with self.assertRaises(LLMError):
                    OpenAIAnalyzer("test-key").analyze(SIGNAL_QUERY, self.engine)
        for error in (HTTPError("https://api.openai.com", 429, "limited", {}, None), TimeoutError()):
            with self.subTest(error=error), patch("llm.urlopen", side_effect=error):
                with self.assertRaises(LLMError) as caught:
                    OpenAIAnalyzer("test-key").analyze(SIGNAL_QUERY, self.engine)
                self.assertNotIn("test-key", str(caught.exception))

    def test_missing_key_never_calls_the_api(self):
        with patch("llm.urlopen") as request, self.assertRaises(LLMError):
            OpenAIAnalyzer("", "test-model").analyze(SIGNAL_QUERY, self.engine)
        request.assert_not_called()

    def test_ui_reuses_analysis_for_manual_followup(self):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest

        question = "Tôi vượt đèn đỏ thì phạt sao?"
        document = payload(question, facts={"vi_pham_den": True})
        with patch.dict(os.environ, {"OPENAI_API_KEY": "", "OPENAI_MODEL": "test-model"}):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=25).run()
            app.selectbox(key="analysis_mode").select("LLM + cơ sở tri thức").run()
            app.text_input(key="llm_api_key").set_value("test-key")
            app.text_area[0].set_value(question)
            with patch("llm.urlopen", return_value=response(document)) as request:
                next(button for button in app.button if button.label == "Tra cứu").click().run()
                self.assertFalse(app.exception)
                self.assertFalse(any("Phạt tiền từ" in item.value for item in app.tabs[0].get("markdown")))
                next(item for item in app.selectbox if item.label == "Loại phương tiện").select("oto")
                next(item for item in app.selectbox if "gây tai nạn" in item.label).select(False)
                app.date_input[0].set_value(date(2025, 1, 1))
                next(button for button in app.button if button.label == "Xem kết quả").click().run()
                self.assertFalse(app.exception)
                request.assert_called_once()
                self.assertTrue(any("18.000.000 đến 20.000.000" in item.value for item in app.tabs[0].get("markdown")))

    def test_ui_shows_api_failure_and_accepts_retry(self):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest

        with patch.dict(os.environ, {"OPENAI_API_KEY": "", "OPENAI_MODEL": "test-model"}):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=25).run()
            app.selectbox(key="analysis_mode").select("LLM + cơ sở tri thức").run()
            app.text_input(key="llm_api_key").set_value("test-key")
            app.text_area[0].set_value(SIGNAL_QUERY)
            with patch("llm.urlopen", side_effect=TimeoutError()):
                next(button for button in app.button if button.label == "Tra cứu").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.error), 1)
            self.assertFalse(any("Phạt tiền từ" in item.value for item in app.tabs[0].get("markdown")))
            with patch("llm.urlopen", return_value=response(payload(SIGNAL_QUERY, facts=SIGNAL_FACTS))):
                next(button for button in app.button if button.label == "Tra cứu").click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertTrue(any("18.000.000 đến 20.000.000" in item.value for item in app.tabs[0].get("markdown")))


@unittest.skipUnless(
    os.environ.get("RUN_LLM_LIVE") == "1" and os.environ.get("OPENAI_API_KEY"),
    "Cần RUN_LLM_LIVE=1 và OPENAI_API_KEY để kiểm thử với OpenAI thật.",
)
class LiveLLMTests(unittest.TestCase):
    def test_live_legal_answers_and_missing_facts(self):
        engine = Engine()
        analyzer = OpenAIAnalyzer()
        for question, expected, references in (
            (SIGNAL_QUERY, "18.000.000 đến 20.000.000",
             "Điểm b khoản 9 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168"),
            ("Ngày 14/08/2026, tôi lái ô tô gia đình chở bé 8 tuổi cao 120 cm ngồi sau, không dùng thiết bị an toàn.",
             "800.000 đến 1.000.000", "Điểm m khoản 3 Điều 6 NĐ168"),
            ("Ngày 15/08/2026, tôi lái ô tô gia đình chở bé 8 tuổi cao 120 cm ngồi sau, không dùng thiết bị an toàn.",
             "Cảnh cáo.", "Khoản 1a Điều 6 NĐ168\nKhoản 1 Điều 2 NĐ238"),
        ):
            with self.subTest(question=question):
                result = answer_from_analysis(engine, analyzer.analyze(question, engine))
                self.assertEqual(result.status, "answer", result.text)
                self.assertIn(expected, result.text)
                self.assertEqual({ref.text for ref in result.evidence},
                                 {clause_label(ref) for ref in references.split("\n")})
        result = answer_from_analysis(engine, analyzer.analyze("Tôi vượt đèn đỏ thì phạt bao nhiêu?", engine))
        self.assertEqual(result.status, "clarify")
        self.assertEqual(set(result.missing), {"vehicle", "event_date", "tai_nan"})


if __name__ == "__main__":
    unittest.main()
