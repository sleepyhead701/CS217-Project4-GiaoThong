"""Kiểm tra luồng demo và các ranh giới dễ áp sai chế tài."""

from datetime import date
from math import isfinite
import unittest

from openpyxl import load_workbook

from engine import Engine, extract
from knowledge import SNAPSHOT, WORKBOOK, clause_label


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()

    def test_dataset_has_300_distinct_primary_references(self):
        cases = self.engine.cases
        self.assertEqual(len(cases), 300)
        self.assertEqual(len({case.reference for case in cases.values()}), 300)
        self.assertEqual(len({case.label.casefold() for case in cases.values()}), 300)

    def test_excel_questions(self):
        statuses = {
            "Trả lời": "answer", "Thiếu dữ liệu phiên bản": "version_gap",
            "Hỏi bổ sung": "clarify", "Loại quy tắc": "excluded", "Không có dữ liệu": "no_data",
        }
        workbook = load_workbook(WORKBOOK, read_only=True, data_only=True)
        try:
            for code, _, question, case_id, expected, _, evidence in workbook["Câu hỏi mẫu"].iter_rows(
                min_row=6, values_only=True
            ):
                with self.subTest(question=code):
                    answer = self.engine.answer(question)
                    self.assertEqual(answer.status, statuses[expected])
                    if case_id:
                        self.assertIn(case_id.split()[0], answer.case_ids)
                    if evidence and answer.status in {"answer", "excluded"}:
                        self.assertEqual(
                            {item.text for item in answer.evidence},
                            {clause_label(line) for line in evidence.splitlines()},
                        )
        finally:
            workbook.close()

    def test_all_rules_can_fire_with_confirmed_facts(self):
        for case_id, rule in self.engine.rules.items():
            with self.subTest(case=case_id):
                facts = {"event_date": SNAPSHOT, "vehicle": sorted(self.engine.vehicle_codes(case_id))[0]}
                for item in rule.checks:
                    check = item[0] if isinstance(item, tuple) else item
                    if isinstance(check.expected, bool):
                        facts[check.key] = check.expected
                    else:
                        low, high, left, _ = check.expected
                        facts[check.key] = low if left else (low + high) / 2 if isfinite(high) else low + 1
                result = self.engine.answer(case_id, facts)
                self.assertEqual(result.status, "answer")
                self.assertEqual(result.case_ids, (case_id,))
                self.assertTrue(result.evidence)

    def test_clarification_keeps_missing_conditions_unknown(self):
        query = "Tôi vượt đèn đỏ thì bị phạt bao nhiêu?"
        result = self.engine.answer(query)
        self.assertEqual(result.missing, ("vehicle", "event_date", "tai_nan"))
        supplied = {"vehicle": "oto", "event_date": SNAPSHOT}
        self.assertEqual(self.engine.answer(query, supplied).missing, ("tai_nan",))
        self.assertEqual(self.engine.answer(query, supplied | {"tai_nan": False}).status, "answer")
        crash = self.engine.answer(query, supplied | {"tai_nan": True})
        self.assertEqual(crash.case_ids, ("GT-6-10-B",))
        self.assertIn("Trừ 10 điểm", crash.text)

    def test_refuses_negated_or_unsupported_scenarios(self):
        for sentence in (
            "Tôi lái ô tô không vượt đèn đỏ và không gây tai nạn ngày 10/11/2026.",
            "Tôi lái mô tô, người ngồi sau không đội mũ ngày 10/11/2026.",
            "Tôi lái mô tô chỉ cầm điện thoại, không sử dụng, ngày 10/11/2026. Không gây tai nạn.",
            "Tôi lái ô tô chạy 64 km/h ở đoạn giới hạn 60 km/h và không gây tai nạn ngày 10/11/2026.",
            "Tôi chỉ ngồi ghế phụ ô tô, đo được 0,25 mg/L khí thở ngày 10/11/2026.",
        ):
            with self.subTest(query=sentence):
                self.assertNotEqual(self.engine.answer(sentence).status, "answer")

    def test_speed_bands_choose_correct_boundary(self):
        for actual, code in ((65, "GT-6-3-A"), (70, "OT05"), (80, "OT05"),
                             (81, "GT-6-6-A"), (95, "GT-6-6-A"), (96, "GT-6-7-A")):
            with self.subTest(speed=actual):
                result = self.engine.answer(
                    f"Ô tô chạy {actual} km/h ở đoạn giới hạn 60 km/h, không gây tai nạn ngày 10/11/2026."
                )
                self.assertEqual((result.status, result.case_ids), ("answer", (code,)))

    def test_generic_motorbike_requires_motorbike_type(self):
        result = self.engine.answer("Tôi lái xe máy vượt đèn đỏ ngày 10/11/2026, không gây tai nạn.")
        self.assertEqual(result.status, "clarify")
        self.assertEqual(result.case_ids, ("GT-7-7-C",))
        self.assertEqual(result.vehicle_options, ("moto", "ganmay"))
        result = self.engine.answer("Tôi lái xe máy không đội mũ ngày 10/11/2026.")
        self.assertEqual(result.missing, ("vehicle",))
        self.assertEqual(result.vehicle_options, ("moto", "ganmay"))

    def test_new_version_starts_on_amendment_date(self):
        question = "Ô tô gia đình chở trẻ 8 tuổi cao 120 cm không dùng thiết bị an toàn."
        self.assertEqual(self.engine.answer(question, {"event_date": date(2025, 12, 31)}).status, "version_gap")
        prior = self.engine.answer(question, {"event_date": date(2026, 8, 14)})
        self.assertEqual(prior.status, "answer")
        self.assertIn("800.000 đến 1.000.000", prior.text)
        current = self.engine.answer(question, {"event_date": date(2026, 8, 15)})
        self.assertEqual(current.status, "answer")
        self.assertIn("Khoản 1 Điều 2 Nghị định 238/2026/NĐ-CP", {item.text for item in current.evidence})

    def test_historical_version_keeps_current_points_out_of_old_sanctions(self):
        question = "Tôi lái ô tô vượt đèn đỏ, không gây tai nạn."
        original = self.engine.answer(question, {"event_date": date(2021, 12, 31)})
        changed = self.engine.answer(question, {"event_date": date(2022, 1, 1)})
        self.assertIn("3.000.000 đến 5.000.000", original.text)
        self.assertIn("4.000.000 đến 6.000.000", changed.text)
        self.assertIn("Tước quyền sử dụng GPLX 1–3 tháng", changed.text)
        self.assertNotIn("Trừ 4 điểm", changed.text)

    def test_confirmation_and_separate_consequence_citations(self):
        rule = "GT-13-8-A"
        query = "Tôi lái ô tô gắn biển số không khớp đăng ký ngày 10/11/2026."
        pending = self.engine.answer(query)
        self.assertEqual(pending.status, "clarify")
        self.assertEqual(pending.case_ids, (rule,))
        self.assertIn("chu_phuong_tien", pending.missing)
        confirmed = self.engine.answer(query, dict.fromkeys(pending.missing, True) | {"chu_phuong_tien": False})
        self.assertEqual(confirmed.status, "answer")
        self.assertIn("Tịch thu biển số xe", confirmed.text)
        self.assertIn("Trừ 10 điểm GPLX", confirmed.text)
        self.assertEqual(
            {ref.text for ref in confirmed.evidence},
            {clause_label(label) for label in (
                "Điểm a khoản 8 Điều 13 NĐ168", "Điểm a khoản 10 Điều 13 NĐ168", "Điểm c khoản 13 Điều 13 NĐ168",
            )},
        )

    def test_owner_directly_driving_uses_article_47_branch(self):
        query = "Tôi lái ô tô gắn biển số không khớp đăng ký ngày 10/11/2026."
        answer = self.engine.answer(query, {"chu_phuong_tien": True})
        self.assertEqual(answer.status, "excluded")
        self.assertIn("Điều 32", answer.text)
        self.assertIn("Điểm a khoản 3 Điều 47", answer.evidence[0].text)

    def test_traffic_officer_instruction_takes_priority(self):
        query = "Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 vì CSGT cho tôi đi."
        answer = self.engine.answer(query)
        self.assertEqual(answer.status, "excluded")
        self.assertIn("khoản 2 Điều 11", answer.evidence[0].text)

    def test_arrow_signal_requires_applicable_signal_confirmation(self):
        query = "Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026, có đèn mũi tên xanh. Không gây tai nạn."
        answer = self.engine.answer(query)
        self.assertEqual(answer.status, "clarify")
        self.assertIn("vi_pham_den", answer.missing)

    def test_relative_date_is_not_an_exact_incident_date(self):
        query = "Tôi lái ô tô vượt đèn đỏ trước ngày 10/11/2026, không gây tai nạn."
        answer = self.engine.answer(query)
        self.assertEqual(answer.status, "clarify")
        self.assertIn("event_date", answer.missing)


class RealQuestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()

    def assert_sanction(self, answer, sanction, references, extra=None):
        self.assertEqual(answer.status, "answer", answer.text)
        self.assertIn(sanction, answer.text)
        if extra:
            self.assertIn(extra, answer.text)
        expected_sources = {
            clause_label(reference): self.engine.urls[reference.rsplit(" ", 1)[-1]]
            for reference in references.split("\n")
        }
        self.assertEqual({ref.text: ref.url for ref in answer.evidence}, expected_sources)

    def test_signal_on_both_sides_of_effective_dates(self):
        original = "Điểm a khoản 5 Điều 5 NĐ100\nĐiểm b khoản 11 Điều 5 NĐ100"
        amended = original + "\nĐiểm đ khoản 34 Điều 2 NĐ123"
        for day, sanction, citations, extra in (
            ("31/12/2021", "3.000.000 đến 5.000.000", original, "Tước quyền sử dụng GPLX 1–3 tháng"),
            ("01/01/2022", "4.000.000 đến 6.000.000", amended, "Tước quyền sử dụng GPLX 1–3 tháng"),
            ("31/12/2024", "4.000.000 đến 6.000.000", amended, "Tước quyền sử dụng GPLX 1–3 tháng"),
            ("01/01/2025", "18.000.000 đến 20.000.000",
             "Điểm b khoản 9 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168", "Trừ 4 điểm GPLX"),
        ):
            with self.subTest(day=day):
                answer = self.engine.answer(
                    f"Tôi lái ô tô qua ngã tư khi đèn đã đỏ ngày {day}, không xảy ra tai nạn."
                )
                self.assert_sanction(answer, sanction, citations, extra)

    def test_date_of_report_does_not_select_the_sanction(self):
        for timeline in (
            "ngày 31/12/2024, nhưng đến 02/01/2025 mới nhận thông báo",
            "ngày 31/12/2024 bị phát hiện ngày 02/01/2025",
        ):
            with self.subTest(timeline=timeline):
                answer = self.engine.answer(f"Ô tô vượt đèn đỏ {timeline}. Không gây tai nạn.")
                self.assert_sanction(
                    answer, "4.000.000 đến 6.000.000",
                    "Điểm a khoản 5 Điều 5 NĐ100\nĐiểm đ khoản 34 Điều 2 NĐ123\n"
                    "Điểm b khoản 11 Điều 5 NĐ100\nKhoản 1 Điều 54 NĐ168",
                )
        answer = self.engine.answer(
            "Ngày 14/08/2026 tôi lái ô tô gia đình chở bé 8 tuổi cao 1m20 ngồi sau, "
            "không dùng ghế trẻ em. Nhận thông báo ngày 16/08/2026."
        )
        self.assert_sanction(answer, "800.000 đến 1.000.000", "Điểm m khoản 3 Điều 6 NĐ168\nĐiều 21 NĐ238")
        for notice in ("Tôi nhận thông báo ô tô vượt đèn đỏ", "Thông báo phạt nguội"):
            with self.subTest(notice=notice):
                answer = self.engine.answer(f"{notice} ngày 02/01/2025. Ô tô vượt đèn đỏ, không gây tai nạn.")
                self.assertEqual(answer.status, "clarify")
                self.assertIn("event_date", answer.missing)

    def test_child_equipment_and_taxi_exemption_on_both_sides_of_amendment(self):
        for vehicle, day in (
            ("ô tô gia đình", "01/01/2026"), ("ô tô gia đình", "14/08/2026"), ("taxi", "14/08/2026"),
        ):
            with self.subTest(vehicle=vehicle, day=day):
                answer = self.engine.answer(
                    f"Ngày {day} tôi lái {vehicle} chở con 8 tuổi cao 1m20 ở ghế sau, không dùng ghế trẻ em."
                )
                self.assert_sanction(answer, "800.000 đến 1.000.000", "Điểm m khoản 3 Điều 6 NĐ168")
        for vehicle, status in (("ô tô gia đình", "answer"), ("taxi", "excluded")):
            with self.subTest(vehicle=vehicle):
                answer = self.engine.answer(
                    f"Ngày 15/08/2026 tôi lái {vehicle} chở con 8 tuổi cao 1m20 ở ghế sau, không dùng ghế trẻ em."
                )
                self.assertEqual(answer.status, status)
                if status == "answer":
                    self.assert_sanction(answer, "Cảnh cáo.", "Khoản 1a Điều 6 NĐ168\nKhoản 1 Điều 2 NĐ238")
                else:
                    self.assertEqual({ref.text for ref in answer.evidence},
                                     {clause_label(ref) for ref in ("Khoản 1a Điều 6 NĐ168", "Khoản 1 Điều 2 NĐ238")})
        answer = self.engine.answer(
            "Ngày 15/08/2026 tôi lái taxi có hai hàng ghế, chở bé 8 tuổi cao 1m20 ngồi ghế trước."
        )
        self.assert_sanction(answer, "800.000 đến 1.000.000",
                             "Điểm m khoản 3 Điều 6 NĐ168\nKhoản 2 Điều 2 và khoản 15 Điều 19 NĐ238")

    def test_child_rule_requires_both_age_and_height_to_be_below_limits(self):
        template = "Ngày 15/08/2026 tôi lái ô tô gia đình chở bé {} ngồi sau không dùng ghế trẻ em."
        for child in ("10 tuổi cao 1m20", "8 tuổi cao 1m35"):
            with self.subTest(child=child):
                self.assertEqual(self.engine.answer(template.format(child)).status, "no_data")
        answer = self.engine.answer(template.format("8 tuổi"))
        self.assertEqual((answer.status, answer.missing), ("clarify", ("chieu_cao",)))

    def test_alcohol_boundary_in_both_units(self):
        for measured, sanction, references, effect in (
            ("0,25 mg/L khí thở", "6.000.000 đến 8.000.000",
             "Điểm c khoản 6 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168", "Trừ 4 điểm GPLX"),
            ("50 mg/100 mL máu", "6.000.000 đến 8.000.000",
             "Điểm c khoản 6 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168", "Trừ 4 điểm GPLX"),
            ("0,251 mg/L khí thở", "18.000.000 đến 20.000.000",
             "Điểm a khoản 9 Điều 6 NĐ168\nĐiểm d khoản 16 Điều 6 NĐ168", "Trừ 10 điểm GPLX"),
            ("0,40 mg/lít khí thở", "18.000.000 đến 20.000.000",
             "Điểm a khoản 9 Điều 6 NĐ168\nĐiểm d khoản 16 Điều 6 NĐ168", "Trừ 10 điểm GPLX"),
            ("80 mg/100 mL máu", "18.000.000 đến 20.000.000",
             "Điểm a khoản 9 Điều 6 NĐ168\nĐiểm d khoản 16 Điều 6 NĐ168", "Trừ 10 điểm GPLX"),
            ("0,401 mg/L khí thở", "30.000.000 đến 40.000.000",
             "Điểm a khoản 11 Điều 6 NĐ168\nĐiểm c khoản 15 Điều 6 NĐ168", "Tước quyền sử dụng GPLX 22–24 tháng"),
        ):
            with self.subTest(measured=measured):
                answer = self.engine.answer(f"Tôi lái ô tô, máy đo báo {measured} vào ngày 10/11/2026. Mức phạt?")
                self.assert_sanction(answer, sanction, references, effect)

    def test_alcohol_followup_and_other_vehicle(self):
        question = "Hôm 10/11/2026 tôi chạy mô tô, thổi cồn lên 0,40. Phạt bao nhiêu?"
        answer = self.engine.answer(question)
        self.assertEqual((answer.status, answer.missing), ("clarify", ("con_khi", "con_mau")))
        self.assert_sanction(
            self.engine.answer(question, {"con_khi": "0,40"}), "6.000.000 đến 8.000.000",
            "Điểm b khoản 8 Điều 7 NĐ168\nĐiểm d khoản 13 Điều 7 NĐ168", "Trừ 10 điểm GPLX",
        )
        answer = self.engine.answer("Tôi đi xe đạp, đo nồng độ cồn 0,2 mg/L khí thở ngày 10/11/2026.")
        self.assert_sanction(answer, "100.000 đến 200.000", "Điểm p khoản 1 Điều 9 NĐ168")
        for measured in ("0 mg/L", "-0,25 mg/L", "0,25 mg/L khí thở và 81 mg/100 mL máu"):
            with self.subTest(measured=measured):
                answer = self.engine.answer(f"Tôi lái ô tô, đo nồng độ cồn {measured} ngày 10/11/2026.")
                self.assertNotEqual(answer.status, "answer")

    def test_speed_limit_from_colloquial_wording(self):
        for speed, sanction, references in (
            ("80", "4.000.000 đến 6.000.000", "Điểm đ khoản 5 Điều 6 NĐ168\nĐiểm a khoản 16 Điều 6 NĐ168"),
            ("80,1", "6.000.000 đến 8.000.000", "Điểm a khoản 6 Điều 6 NĐ168\nĐiểm b khoản 16 Điều 6 NĐ168"),
        ):
            with self.subTest(speed=speed):
                answer = self.engine.answer(
                    f"Tôi chạy ô tô {speed}km/h đoạn đường chỉ cho chạy 60km/h, không có tai nạn hôm 10/11/2026."
                )
                self.assert_sanction(answer, sanction, references)

    def test_crash_exists_but_cause_is_unclear(self):
        for detail in ("có xảy ra tai nạn", "xe phía sau gây tai nạn"):
            with self.subTest(detail=detail):
                query = f"Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026, {detail}."
                answer = self.engine.answer(query)
                self.assertEqual((answer.status, answer.missing), ("clarify", ("tai_nan",)))
                self.assert_sanction(
                    self.engine.answer(query, {"tai_nan": True}), "20.000.000 đến 22.000.000",
                    "Điểm b khoản 10 Điều 6 NĐ168\nĐiểm d khoản 16 Điều 6 NĐ168", "Trừ 10 điểm GPLX",
                )


class LanguageRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=Engine()

    def test_spoken_height_keeps_the_legal_boundary(self):
        for height,status in (("mot met ba muoi bon","answer"),("mot met ba muoi lam","no_data"),
                              ("mot met hai","clarify"),("mot met le bon muoi","clarify")):
            with self.subTest(height=height):
                result=self.engine.answer(
                    f"Ngay 15/08/2026 toi cam lai xe hop nha minh, cho con chin tuoi cao {height}, thieu ghe an toan."
                )
                self.assertEqual(result.status,status)
                if status=="clarify":
                    self.assertIn("chieu_cao",result.missing)

    def test_paraphrased_signal_preserves_negation_and_causality(self):
        for continuation in ("không đi qua","chưa chạy qua","vẫn chưa đi qua"):
            with self.subTest(continuation=continuation):
                result=self.engine.answer(
                    f"Ngày 10/11/2026 tôi lái xế hộp, đèn bắt dừng mà tôi {continuation}, chẳng có tai nạn."
                )
                self.assertNotEqual(result.status,"answer")
        facts=extract("Tôi lái xế hộp qua ngã tư khi đèn bắt dừng, không ai bị thương ngày 10/11/2026.")
        self.assertIsNone(facts["tai_nan"])

    def test_colloquial_speed_preserves_both_sides_of_twenty(self):
        for actual,code in (("80","OT05"),("80,01","GT-6-6-A")):
            with self.subTest(speed=actual):
                result=self.engine.answer(
                    f"Hôm 10/11/2026 tôi cầm lái xế hộp, kim đồng hồ chỉ {actual} km/h "
                    "còn biển cho phép 60 km/h. Chẳng có tai nạn."
                )
                self.assertEqual((result.status,result.case_ids),("answer",(code,)))

    def test_unknown_measurement_requests_context_without_a_fine(self):
        result=self.engine.answer("Tôi lái ô tô có kết quả đo 0,32, không rõ đơn vị ngày 10/11/2026.")
        self.assertEqual(result.status,"clarify")
        self.assertFalse(result.evidence)
        self.assertFalse(result.case_ids)

    def test_passenger_does_not_become_the_driver_after_normalization(self):
        result=self.engine.answer(
            "Ngày 10/11/2026 tôi không cầm lái xế hộp, tôi chỉ ngồi ghế phụ, được đo nồng độ cồn 0,25 mg/L."
        )
        self.assertNotEqual(result.status,"answer")


if __name__ == "__main__":
    unittest.main()
