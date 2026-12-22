"""Tình huống đối chứng tự dựng từ điều kiện IF. Không dùng nhãn IT100."""

from unittest import TestCase
from engine import Engine, extract

D = " ngày 30/09/2026"


class ParticipantsTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = Engine()

    def check(self, q, k):
        a = self.e.answer(q + D)
        self.assertEqual(
            (a.status, a.case_ids), ("answer", (k,)), q + " " + str(a.missing)
        )
        self.assertTrue(a.evidence and a.trace)

    def test_seat(self):
        q = "Tôi lái ô tô đang chạy, hành khách không cài dây an toàn ở ghế có dây. "
        self.check(q + "Hỏi cho tài xế", "OT02")
        self.check(q + "Hỏi cho hành khách", "GT-12-4")
        self.check("Tôi lái ô tô trên đường mà quên thắt dây an toàn", "OT01")
        self.check(
            "Tôi ngồi ghế phụ có dây đai, tôi không cài dây an toàn khi ô tô đang chạy",
            "GT-12-4",
        )
        self.assertNotEqual(
            self.e.answer(
                "Tôi là hành khách không cài dây an toàn khi ô tô đang chạy" + D
            ).status,
            "answer",
        )
        self.assertNotEqual(
            self.e.answer(
                "Tôi là hành khách, xe đang dừng yên, ô tô có ghế có dây, không cài dây an toàn"
                + D
            ).status,
            "answer",
        )

    def test_subject_changes(self):
        self.check("Tôi đi mô tô trên đường không đội mũ bảo hiểm", "XM01")
        self.check(
            "Tôi là người ngồi sau trên mô tô đang chạy, không đội mũ bảo hiểm",
            "GT-12-5-B",
        )
        self.check("Tôi là người ngồi sau trên mô tô đang chạy, dùng ô", "GT-12-2-D")
        self.check("Tôi là người ngồi sau xe đạp đang chạy, dùng dù", "GT-12-1")
        self.check(
            "Tôi là người ngồi sau xe đạp đang chạy, dùng chân đẩy xe khác", "GT-12-2-Đ"
        )
        self.check(
            "Tôi là người ngồi sau trên mô tô, đứng trên yên khi xe đang chạy",
            "GT-12-5-A",
        )
        self.check("Tôi lái mô tô chở người ngồi sau che ô, không gây tai nạn", "XM10")
        self.assertNotEqual(
            self.e.answer("Tôi lái mô tô, người ngồi sau không đội mũ" + D).status,
            "answer",
        )

    def test_negative_transfer(self):
        for q in [
            "Tôi là hành khách ô tô, tài xế vượt đèn đỏ không gây tai nạn",
            "Tôi ngồi sau xe mô tô, người lái không đội mũ",
            "Tôi ngồi sau xe mô tô đang đỗ, không đội mũ",
            "Tôi là hành khách ngồi ghế có dây nhưng ô tô chưa khởi hành, tôi không cài dây an toàn",
            "Tôi là hành khách trên ô tô, người lái không cài dây an toàn khi đang chạy, ghế có dây",
            "Tôi lái ô tô không biết hành khách có cài dây an toàn hay không",
        ]:
            self.assertNotEqual(self.e.answer(q + D).status, "answer", q)
        q = "Tôi lái ô tô, xe đi mượn, tôi là chủ xe, gắn biển số khác giấy đăng ký" + D
        self.assertEqual(
            self.e.answer(q, interpreted={"chu_phuong_tien": False}).status, "clarify"
        )

    def test_fully_ambiguous_seat(self):
        q = (
            "Ô tô, tài xế chở hành khách không cài dây an toàn khi xe đang chạy, ghế có dây"
            + D
        )
        a = self.e.answer(q)
        self.assertEqual(a.status, "clarify")
        self.assertIn("hoi_khach", a.missing)
        for who, code in [(True, "GT-12-4"), (False, "OT02")]:
            self.assertEqual(self.e.answer(q, {"hoi_khach": who}).case_ids, (code,))

    def test_age_context(self):
        q = "Tôi 17 tuổi lái ô tô chạy quá tốc độ 15 km/h, không gây tai nạn"
        self.assertEqual(self.e.answer(q+D).status, "no_data")
        q = "Tôi lái ô tô, hành khách không cài dây an toàn ở ghế có dây"
        self.assertTrue({"GT-12-4","OT02"} <= self.e.candidates(q).keys())
        self.check(q,"OT02")

    def test_owner(self):
        q = "Tôi lái ô tô gắn biển số khác giấy đăng ký, "
        self.check(q + "xe đứng tên người khác", "GT-13-8-A")
        self.assertEqual(
            self.e.answer(q + "tôi đồng thời là chủ xe" + D).status, "excluded"
        )
        self.assertEqual(
            self.e.answer(q + "tôi là chủ xe nhưng xe đi mượn" + D).status, "clarify"
        )

    def test_scope(self):
        for q in (
            "Tôi lái mô tô không chắc người ngồi sau có dùng ô, không gây tai nạn",
            "Tôi là hành khách đi mô tô không hề dùng ô",
            "Tôi đi xe đạp thiếu phanh",
            "Tôi đi bộ vào cao tốc",
            "Tôi lái ô tô đỗ xe trên dốc không chèn bánh",
            "Tôi đi mô tô chở bé 15 tuổi",
        ):
            self.assertNotEqual(self.e.answer(q + D).status, "answer", q)
        self.assertIsNone(extract("Tôi chở con 14 tuổi trên mô tô")["tuoi_lai"])

    def test_unambiguous_subjects(self):
        for k, q in [
            (
                "GT-10-2-A",
                "Tôi đi bộ vào cao tốc, không phải nhân viên bảo trì cao tốc",
            ),
            ("GT-10-1-C", "Tôi đi bộ không tuân theo hiệu lệnh của CSGT"),
            ("GT-11-2-A", "Tôi dắt bò không tuân theo hiệu lệnh của CSGT"),
            ("GT-11-3", "Tôi dắt bò vào đường cao tốc"),
            ("GT-11-1-C", "Tôi dắt vật nuôi phóng uế trên vỉa hè mà không dọn sạch"),
            (
                "GT-11-1-A",
                "Tôi điều khiển xe ngựa kéo chuyển hướng không báo hiệu bằng tay",
            ),
            (
                "GT-11-1-D",
                "Tôi dắt trâu đi trên đường trong điều kiện không an toàn cho người và phương tiện",
            ),
            ("GT-11-1-E", "Tôi để bò kéo xe trên đường không có người điều khiển"),
            ("GT-11-1-G", "Tôi lái xe ngựa kéo thiếu báo hiệu theo quy định"),
            ("GT-11-2-C", "Tôi dẫn bò vào phần đường của xe cơ giới ngoài cao tốc"),
            ("GT-15-1", "Tôi đi xe đạp thiếu chuông, loại xe này phải có chuông"),
            ("GT-15-2", "Tôi đi xe đạp thiếu phanh, xe phải có phanh"),
            (
                "GT-6-2-D",
                "Tôi lái ô tô đỗ xe trên dốc không chèn bánh và không gây tai nạn",
            ),
            (
                "GT-7-3-C",
                "Tôi lái mô tô dừng xe trên cầu ngoài cao tốc, không gây tai nạn",
            ),
            ("GT-12-2-B", "Tôi đá bóng giữa lòng đường nơi cấm đá bóng"),
            (
                "GT-12-6-D",
                "Tôi sử dụng trái phép dải phân cách giữa đường đôi để bán hàng",
            ),
            ("GT-12-7", "Tôi chiếm dụng vỉa hè trái phép để kinh doanh ăn uống"),
            ("GT-18-1", "Tôi 15 tuổi lái ô tô"),
            ("GT-18-6", "Tôi 16 tuổi lái ô tô"),
            ("XM14", "Tôi 17 tuổi lái mô tô"),
        ]:
            with self.subTest(code=k):
                self.check(q, k)

    def test_quantity(self):
        for q, n in [
            ("vận tốc đo được 74 km/h, biển hạn chế tốc độ 60 km/h", 14),
            ("vượt 9 km/h so với giới hạn", 9),
            ("chạy nhanh hơn quy định 12 km/h", 12),
            ("chạy 79 km/h, tốc độ tối đa 65 km/h", 14),
            ("chạy 79 km/h, tốc độ tối đa 65 km/h, vượt tốc độ 16 km/h", None),
            ("chạy khoảng 78 km/h, tốc độ tối đa 60 km/h", None),
            ("chưa rõ có chạy quá tốc độ 10 km/h hay không", None),
        ]:
            self.assertEqual(extract(q)["vuot_toc_do"], n, q)
