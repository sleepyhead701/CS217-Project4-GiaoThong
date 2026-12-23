import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import official_v2 as v
from frozen_fixture import original_source


class BenchmarkV2Tests(unittest.TestCase):
    def test_development_engine_cannot_run_frozen_benchmark(self):
        with self.assertRaisesRegex(ValueError, "Release mismatch"):
            v.verify()

    def test_hybrid_plan(self):
        # Verify the actual release, including the previous version of this test.
        # All data and unchanged files must still match the checkout on disk.
        changed = {"app.py", "engine.py", "language_scope.py", "llm.py", "measures.py", "test_v2.py"}
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for name in v.core.read(v.LOCK)["files"]:
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(original_source(name) if name in changed else (v.ROOT / name).read_bytes())
            with patch.object(v, "ROOT", root):
                release = v.verify()
        with TemporaryDirectory() as tmp, patch.object(v, "OUT", Path(tmp)):
            rows = [r for ds in v.DATASETS for r in v.setup(ds, release)["records"]]
            self.assertEqual(len(rows), 360)
            self.assertEqual({r["system"] for r in rows}, {"hybrid"})
            self.assertEqual(len({(r["case_id"], r["model"]) for r in rows}), 360)

    def test_safety(self):
        balance = {"DAILY": dict(total=10, used=4.44, remaining=5.56),
                   "MONTHLY": dict(total=100, used=4.44, remaining=95.56)}
        v.guard(balance, 1, 0, 360)
        with self.assertRaises(ValueError):
            v.guard(balance, 1, 540)
        for period in balance:
            with patch.dict(balance[period], remaining=2):
                with self.assertRaises((ValueError, RuntimeError)):
                    v.guard(balance, 1, 0)
        with patch.dict(balance["DAILY"], total=20):
            with self.assertRaises(ValueError):
                v.guard(balance, 1, 0)

    def test_resume(self):
        with TemporaryDirectory() as tmp, patch.object(v, "OUT", Path(tmp)):
            doc = v.setup("h30", "release")
            doc["records"][0].update(state="pending", attempts=[{}])
            v.core.bm.save_result(v.OUT / "h30.json", doc)
            r = v.setup("h30", "release")["records"][0]
            self.assertEqual(r["state"], "not_run")
            self.assertEqual(r["attempts"][0]["error"], "Interrupted")
            with self.assertRaises(ValueError):
                v.setup("h30", "other")
