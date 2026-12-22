"""Independent synthetic checks derived from the workbook, no benchmark imports."""

from unittest import TestCase
from engine import Engine, extract
from knowledge import OWNER_RULES
from rules import flag

D = " ngày 21/09/2026"


class InferenceSafety(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()

    def check_case(self, code, question):
        result = self.engine.answer(question + D)
        self.assertEqual(
            (result.status, result.case_ids), ("answer", (code,)), (code, result)
        )
        self.assertTrue(result.evidence and result.trace)

    def test_owner_premises_retained(self):
        for code in OWNER_RULES:
            self.assertIn(
                flag("chu_phuong_tien", False, exception=True),
                self.engine.rules[code].checks,
            )
        q = "Tôi lái ô tô gắn biển số khác giấy đăng ký" + D
        self.assertIn("chu_phuong_tien", self.engine.answer(q).missing)
        self.assertEqual(self.engine.answer(q + ", tôi là chủ xe").status, "excluded")

    def test_inspection_bands(self):
        for name, low, high in [
            ("ô tô", "GT-13-5-A", "GT-13-6-B"),
            ("xe máy chuyên dùng", "GT-16-1-Đ", "GT-16-2-B"),
        ]:
            q = f"Tôi lái {name}, xe đi mượn, đăng kiểm hết hạn "
            for time, code in [
                ("0,5 tháng", low),
                ("1 tháng", high),
                ("3 tháng", high),
            ]:
                self.check_case(code, q + time)
            for time in [
                "hơn 1 tháng",
                "30 ngày",
                "khoảng 2 tháng",
                "1 năm 2 tháng",
                "1 tháng hoặc 2 tháng",
            ]:
                self.assertNotEqual(
                    self.engine.answer(q + time + D).status, "answer", time
                )

    def test_equipment(self):
        for code, text in [
            ("GT-13-2-B", "Tôi lái ô tô không có còi"),
            ("GT-13-5-B", "Tôi lái ô tô phanh mất tác dụng"),
            ("GT-14-1-D", "Tôi điều khiển mô tô thiếu phanh"),
            ("GT-16-1-B", "Tôi lái xe máy chuyên dùng thiếu phanh"),
            ("GT-14-1-A", "Tôi đi mô tô thiếu gương chiếu hậu bên trái"),
            ("GT-13-8-B", "Tôi lái ô tô có biển số bị che kín"),
            ("GT-14-3-B", "Tôi lái mô tô che kín biển số"),
            ("GT-17-2-A", "Tôi lái ô tô chở đất đá nhưng không phủ bạt"),
            ("GT-13-8-A", "Tôi lái ô tô xe đi mượn, biển số không khớp đăng ký"),
            ("GT-18-4-C", "Tôi lái ô tô không có bảo hiểm bắt buộc"),
            ("GT-19-1", "Tôi lái xe máy chuyên dùng không có bảo hiểm bắt buộc"),
        ]:
            with self.subTest(code=code):
                self.check_case(code, text)

    def test_do_not_infer_from_topic(self):
        for q in [
            "Ô tô phanh mất tác dụng",
            "Tôi không lái mô tô thiếu phanh",
            "Tôi lái mô tô, chưa rõ có thiếu gương trái không",
            "Tôi lái mô tô không thiếu gương trái",
            "Tôi lái ô tô không che kín biển số",
            "Tôi lái ô tô, chỉ quên mang bảo hiểm bắt buộc",
            "Tôi lái ô tô chở vật liệu xây dựng đã che đậy đúng quy định",
            "Tôi lái ô tô chở đất đá",
            "Tôi lái ô tô, không rõ đăng kiểm hết hạn 3 tháng chưa",
            "Tôi lái ô tô, xe đi mượn, đăng kiểm hết hạn 3 tuần",
        ]:
            with self.subTest(q=q):
                self.assertNotEqual(self.engine.answer(q + D).status, "answer")

    def test_units_and_conflicts(self):
        for speed, expected in [
            ("chạy với vận tốc 63 km/giờ, biển báo 50 km/giờ", 13),
            ("giới hạn tốc độ 45 km/h, tốc độ đo được 54 km/h", 9),
            ("chạy 63 km/h, giới hạn 50 km/h, vượt tốc độ 10 km/h", None),
            ("chạy 50 km/h", None),
            ("giới hạn 50 km/h", None),
            ("vượt tốc độ cho phép 10 km/h", 10),
            ("chưa chắc vượt tốc độ cho phép 12 km/h", None),
            ("không vượt tốc độ cho phép 12 km/h", None),
        ]:
            self.assertEqual(extract(speed)["vuot_toc_do"], expected, speed)
        self.assertEqual(str(extract("0,33 mg trên lít khí thở")["con_khi"]), "0.33")
        self.assertIsNone(extract("0,33 mg")["con_khi"])
        self.assertIsNone(extract("0,3 mg/l hoặc 0,5 mg/l")["con_khi"])

    def test_remaining_workbook_scenarios(self):
        # Each input states the necessary predicates. No expected amount is used for inference.
        for code, q in [
            ("GT-13-1", "ô tô thiết kế có kính chắn gió nhưng thiếu kính chắn gió"),
            ("GT-13-2-C", "ô tô thiếu bộ phận giảm thanh"),
            ("GT-14-2-D", "mô tô thiếu bộ phận giảm khói"),
            (
                "GT-13-3-B",
                "ô tô có hệ thống chuyển hướng không đạt tiêu chuẩn an toàn kỹ thuật",
            ),
            ("GT-13-3-C", "ô tô lốp sai kích cỡ so với thiết kế"),
            ("GT-13-5-D", "ô tô dùng còi vượt âm lượng cho phép"),
            (
                "GT-13-7-A",
                "ô tô xe đi mượn đăng ký tạm thời hoạt động vượt tuyến cho phép",
            ),
            (
                "GT-13-7-B",
                "ô tô xe đi mượn, xe phải gắn biển số nhưng không gắn biển số nào",
            ),
            (
                "GT-16-1-A",
                "xe máy chuyên dùng xe đi mượn, xe phải có biển số nhưng không gắn biển số nào",
            ),
            ("GT-14-3-A", "mô tô xe đi mượn biển số không khớp đăng ký"),
            ("GT-16-2-D", "xe máy chuyên dùng xe đi mượn biển số khác đăng ký"),
            ("GT-13-9-B", "ô tô xe đi mượn lắp ráp trái quy định"),
            ("GT-14-1-B", "mô tô đèn xi nhan bị hỏng"),
            ("GT-14-1-Đ", "mô tô lắp đèn chiếu sáng hướng về phía sau"),
            ("GT-14-2-Đ", "mô tô dùng còi sai quy chuẩn kỹ thuật"),
            ("GT-16-1-C", "xe máy chuyên dùng lắp bộ phận chuyên dùng sai vị trí"),
            (
                "GT-16-2-A",
                "xe máy chuyên dùng xe đi mượn, hoạt động ngoài phạm vi được phép",
            ),
            ("GT-16-3", "xe máy chuyên dùng cải tạo trái quy định"),
            ("GT-17-1", "ô tô trong đô thị không đảm bảo vệ sinh"),
            ("GT-17-2-B", "ô tô kéo đất ra đường gây mất an toàn giao thông"),
            ("GT-17-4", "ô tô đổ trái phép phế thải ra đường phố"),
            (
                "GT-19-2",
                "xe máy chuyên dùng không có chứng chỉ điều khiển xe máy chuyên dùng",
            ),
            ("GT-6-3-B", "ô tô cá nhân bật đèn pha khi gặp người đi bộ đang qua đường"),
            ("GT-6-9-C", "ô tô không tuân theo hiệu lệnh của CSGT"),
        ]:
            with self.subTest(code=code):
                self.check_case(code, "Tôi lái " + q)
