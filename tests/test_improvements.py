import unittest
from engine import Engine, extract


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = Engine()

    def test_semantic(self):
        q = "Ô tô vượt xe ở nơi bị cấm vượt"
        self.assertIn("GT-6-5-A", self.e.candidates(q))
        self.assertNotIn("GT-6-5-A", Engine(embedding=False).candidates(q))
        self.assertNotEqual(self.e.answer(q).status, "answer")
        self.assertEqual(self.e.candidates("xin giá vàng"), {})
        self.assertEqual(self.e.candidates("OT01"), {"OT01": {"OT01"}})
        self.assertIn("GT-6-12", self.e.candidates("tài xế ô tô đánh võng"))

    def test_scope(self):
        q = "Ô tô vượt đèn đỏ ngày 18/8/2026, "
        self.assertEqual(self.e.answer(q + "ko hề gây ra tai nạn").status, "answer")
        for note in (
            "chưa rõ có gây tai nạn",
            "hình như không gây tai nạn",
            "không gây tai nạn nhưng lại gây tai nạn",
        ):
            a = self.e.answer(q + note, interpreted={"tai_nan": False})
            self.assertEqual(a.status, "clarify", note)
            self.assertIn("tai_nan", a.missing)
        self.assertFalse(extract("không hề vượt đèn đỏ")["vi_pham_den"])
        self.assertIsNone(extract("không rõ có vượt đèn đỏ hay không")["vi_pham_den"])
        self.assertIsNone(extract("không chắc chạy quá tốc độ 15 km/h")["vuot_toc_do"])
        self.assertIsNone(extract("hình như 0,35 mg/l khí thở")["con_khi"])
        self.assertIsNone(extract("không ai bị thương")["tai_nan"])
        self.assertTrue(extract(q + "chưa rõ ngày nhận thư")["vi_pham_den"])

    def test_scope_ambiguity(self):
        q = "Ngày 2/2/2028 ô tô vượt đèn đỏ không gây tai nạn. Tài liệu có ghi ngày hiệu lực?"
        self.assertEqual(self.e.answer(q).status, "version_gap")
        self.assertIsNone(extract("Liệu có gây tai nạn hay không?")["tai_nan"])
        self.assertFalse(
            extract("Tài xế đã cài dây an toàn khi lái ô tô")["dai_tai_xe"]
        )
        self.assertIsNone(extract("Hành khách đã cài dây an toàn")["dai_tai_xe"])

    def test_new_predicates(self):
        for q, k in [
            ("Tôi đi xe đạp buông cả hai tay", "GT-9-2-A"),
            ("Ô tô GPLX hết hạn 11 tháng", "GT-18-8-A"),
            ("Ô tô GPLX hết hạn 1 năm", "GT-18-9-A"),
            ("Tôi lái mô tô chở 3 hành khách", "GT-7-3-B"),
            ("Ô tô đánh võng không tái phạm, không gây tai nạn", "GT-6-12"),
            ("Ô tô đánh võng không tái phạm, gây ra tai nạn", "GT-6-13"),
            ("Ô tô đánh võng tái phạm, không gây tai nạn", "GT-6-14"),
            ("Tôi phơi lúa trên đường bộ", "GT-12-2-G"),
            ("Tôi lái ô tô trong hầm không bật đèn cốt", "GT-6-3-N"),
            ("Ô tô đang chạy ngoài hầm không bật đèn chiếu sáng lúc 18:00", "GT-6-3-G"),
        ]:
            a = self.e.answer(q + " ngày 12/03/2026")
            self.assertEqual((a.status, a.case_ids), ("answer", (k,)), (q, a))
            self.assertTrue(a.trace and a.evidence)
        for q in (
            "Ô tô đánh võng",
            "Ô tô đánh võng tái phạm gây tai nạn",
            "Ô tô GPLX hết hạn 1,5 tháng",
            "Hình như tôi phơi lúa trên đường bộ",
            "Tôi không phơi lúa trên đường bộ",
            "Ô tô đang chạy ngoài hầm không bật đèn chiếu sáng lúc 06:00",
        ):
            self.assertNotEqual(
                self.e.answer(q + " ngày 12/03/2026").status, "answer", q
            )
