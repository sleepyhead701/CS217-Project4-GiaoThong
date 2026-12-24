from datetime import date
from unittest import TestCase
from consistency import analyze, scan_intervals, version_windows


class ConsistencyTests(TestCase):
    def test_slide_12_weather(self):
        pairs = [
            ("Sunny", "Warm"),
            ("Warm", "Swim"),
            ("Rainy", "Not Warm"),
            ("Cold", "StayHome"),
            ("Sunny", "Not Rainy"),
            ("Warm", "Not StayHome"),
            ("Sunny", "StayHome"),
        ]
        result = analyze([(i, [[a]], [b]) for i, (a, b) in enumerate(pairs, 1)])
        self.assertEqual(result["conflicts"], [7])
        self.assertEqual(result["trial_removed"], [7])

    def test_five_domains(self):
        # Five small implication systems independent of the traffic dataset.
        for a, b, c in [
            ("rain", "wet", "slippery"),
            ("enrolled", "student", "library"),
            ("metal", "conductive", "test"),
            ("member", "discount", "coupon"),
            ("router", "connected", "online"),
        ]:
            rules = [
                ("first", [[a]], [a, b]),
                ("next", [[b]], [c]),
                ("direct", [[a]], [c]),
                ("negative", [[a]], ["Not " + c]),
                ("loop", [[c]], [a]),
            ]
            r = analyze(rules)
            self.assertEqual(r["trivial"], ["first"])
            self.assertIn("direct", r["redundant"])
            self.assertIn("negative", r["conflicts"])
            self.assertIn("loop", r["cycles"])

    def test_disjunction_and_conjunction(self):
        r = analyze([("1", [["A"], ["D"]], ["B"]), ("2", [["A", "B"]], ["C"])])
        self.assertEqual(r["before"], 3)
        self.assertEqual(r["shortened"], [["2", "B"]])
        self.assertNotIn(
            "cycles", analyze([("a", [["A", "B"]], ["C"]), ("c", [["C"]], ["A"])])
        )

    def test_boundaries(self):
        for left, right, kind in [
            (True, True, "overlap"),
            (False, False, "gap"),
            (True, False, None),
        ]:
            e = scan_intervals([("x", (0, 5, True, right)), ("y", (5, 10, left, True))])
            self.assertEqual(e[0][0] if e else None, kind)
        d = lambda i: date(2025, 1, i)
        for start, kind in [(2, "overlap"), (3, None), (4, "gap")]:
            e = version_windows([("x", d(1), d(2)), ("y", d(start), d(5))])
            self.assertEqual(e[0][0] if e else None, kind)
