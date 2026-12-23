"""Regression cases for speed roles and multi-turn clarification."""
import unittest
from engine import Engine, SNAPSHOT


class SpeedDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()

    def ask(self, text, **fields):
        return self.engine.answer(text, {'event_date': SNAPSHOT, **fields})

    def test_followup(self):
        q = "Tôi chạy xe trên cao tốc với tốc độ 60km/h thì tôi có bị phạt không?"
        self.assertEqual(self.ask(q).missing, ("vehicle", "speed_min", "speed_max"))
        self.assertEqual(self.ask(q, vehicle="oto").missing, ("speed_min", "speed_max"))
        r = self.ask(q, vehicle="oto", speed_max=50)
        self.assertEqual(r.missing, ("tai_nan",))
        r = self.ask(q, vehicle="oto", speed_max=50, tai_nan=False)
        self.assertEqual((r.status, r.case_ids), ("answer", ("OT05",)))
        self.assertIn("60 − 50 = 10", " ".join(r.trace))

    def test_lower(self):
        q = "Tôi lái ô tô trên cao tốc chạy 60 km/h, biển tốc độ tối thiểu 80 km/h, không gây tai nạn."
        r = self.ask(q)
        self.assertEqual((r.status, r.case_ids), ("answer", ("GT-6-3-O",)))
        self.assertIn("60 < 80", " ".join(r.trace))

    def test_bounds(self):
        for speed in (60, 70, 90):
            r = self.ask(f"Ô tô chạy {speed} km/h, tối thiểu 60 km/h, tối đa 90 km/h")
            self.assertEqual(r.status, "excluded")
            self.assertFalse(r.evidence)

    def test_conflicts(self):
        for phrase in ("tối thiểu 90 km/h, tối đa 50 km/h", "giới hạn 50 km/h, vượt tốc độ 12 km/h",
                       "hoặc chạy 80 km/h", "giới hạn 50 km/h và vượt đèn đỏ"):
            self.assertEqual(self.ask("Ô tô chạy 60 km/h, " + phrase).status, "clarify")

    def test_negation(self):
        self.assertNotEqual(self.ask("Ô tô không chạy 60 km/h, tối thiểu 80 km/h").status, "answer")

    def test_vehicle(self):
        r = self.ask("Tôi đi xe tay ga vượt đèn đỏ không gây tai nạn")
        self.assertEqual(set(r.vehicle_options), {"moto","ganmay"})
        r = self.ask("Tôi đi xe máy vượt đèn đỏ không gây tai nạn", vehicle="moto")
        self.assertEqual(r.status,"answer")
