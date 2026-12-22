from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import official_benchmark as ob


class TestOfficial(TestCase):
    def test_offline_plan(self):
        with (
            patch.object(ob.proxy, "auth", side_effect=AssertionError),
            patch.object(ob.proxy, "attempt", side_effect=AssertionError),
        ):
            self.assertEqual(len(ob.check_reuse()), 200)
            self.assertEqual([len(ob.jobs(k)) for k in ob.BLIND], [200, 200, 120])
            self.assertTrue(all(s == "hybrid" for _, s, _ in ob.jobs("it100")))

    def test_mocked_checkpoint(self):
        with (
            TemporaryDirectory() as folder,
            patch.object(ob, "questions", return_value={"EX": "Example"}),
            patch.object(ob.bm, "Engine"),
            patch.object(
                ob,
                "safe_quota",
                return_value={
                    "DAILY": {"used": 0, "remaining": 10},
                    "MONTHLY": {"used": 0, "remaining": 100},
                },
            ) as quota,
            patch.object(ob.proxy, "auth", return_value=("", {}, 10**12)),
            patch.object(ob.proxy, "attempt") as send,
        ):
            path = Path(folder) / "sim.json"
            fake = dict(
                status="no_data",
                missing=[],
                penalty=None,
                citations=[],
                answer="Không có dữ liệu.",
            )
            send.return_value = ({"http": 200, "seconds": 1}, fake)
            d = ob.setup("rw50", "demo", path)
            ob.execute("rw50", d, path, 1, None)
            self.assertEqual(send.call_args.args[2], {"question": "Example"})
            self.assertEqual(set(send.call_args.args[1]), {"sources"})
            d = ob.setup("rw50", "demo", path)
            self.assertEqual(d["records"][0]["state"], "completed")
            with self.assertRaises(ValueError):
                ob.setup("rw50", "different", path)
            quota.return_value["DAILY"]["used"] = 8
            with self.assertRaises(RuntimeError):
                ob.execute("rw50", d, path, 2, None)
            self.assertEqual(send.call_count, 1)
            quota.return_value["DAILY"]["used"] = 0
            send.return_value = ({"http": 429, "error": "TransportFailure"}, None)
            with self.assertRaises(RuntimeError):
                ob.execute("rw50", d, path, 2, None)
            self.assertEqual(send.call_count, 2)
            d = ob.setup("rw50", "demo", path)
            self.assertEqual(d["records"][1]["state"], "not_run")
            d["records"][1]["state"] = "pending"
            ob.bm.save_result(path, d)
            self.assertEqual(
                ob.setup("rw50", "demo", path)["records"][1]["attempts"][-1]["error"],
                "Interrupted",
            )

    def test_scoring_simulated_only(self):
        with (
            TemporaryDirectory() as folder,
            patch.object(ob, "OUT", Path(folder)),
            patch.object(ob, "verify_release", return_value="demo"),
            patch.object(ob, "questions", return_value={"EX": "Example"}),
            patch.object(ob.bm, "load_dataset") as dataset,
        ):
            path = ob.OUT / "h30.json"
            d = ob.setup("h30", "demo", path)
            fake = dict(
                status="no_data",
                penalty=None,
                missing=[],
                citations=[],
                answer="Không có dữ liệu.",
            )
            dataset.return_value = {
                "sources": {},
                "cases": [dict(id="EX", question="Example", expected=fake)],
            }
            for r in d["records"]:
                r.update(state="completed", prediction=fake, seconds=1)
            ob.bm.save_result(path, d)
            ob.bm.save_result(
                ob.OUT / "h30_rules.json",
                dict(
                    configuration={"release": "demo"},
                    records=[
                        dict(
                            case_id="EX",
                            system="rules",
                            model="",
                            state="completed",
                            prediction=fake,
                        )
                    ],
                ),
            )
            ob.score_completed("h30")
            self.assertEqual(len(ob.read(ob.OUT / "h30_scores.json")["summary"]), 5)
