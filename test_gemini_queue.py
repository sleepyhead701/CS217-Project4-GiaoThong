"""Kiểm thử thời gian ảo. Không dùng API key hoặc kết nối mạng thật."""
import io
import json
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError

import gemini_queue as g
from llm import GeminiRequestError


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.args = Namespace(rpm=2, tpm=125000, rpd=20, retry_errors=False)

    def test_reset_and_limits(self):
        now = datetime(2026, 3, 8, tzinfo=g.PACIFIC).timestamp()
        self.assertEqual(g.next_day(now) - now, 23 * 3600 + 10)
        state = {"used": 1, "minute": [[now, 90000]], "reset": g.next_day(now)}
        self.assertEqual(g.ready_at(state, self.args, now, 100), now + 30.5)
        self.assertEqual(g.ready_at(state, self.args, now, 50000), now + 61)
        state["used"] = 20
        self.assertEqual(g.ready_at(state, self.args, now), g.next_day(now))
        g.ready_at(state, self.args, g.next_day(now))
        self.assertEqual(state["used"], 0)

    def test_retry_info(self):
        error = HTTPError("fake", 429, "", {"Retry-After": "12"},
                          io.BytesIO(b'{"retryDelay":"23.1s","quotaId":"RequestsPerDay"}'))
        info = GeminiRequestError.from_http(error)
        self.assertTrue(info.daily)
        self.assertEqual(info.retry_after, 23.1)

    def test_simulate_full_run(self):
        now = [1797900000.0]
        calls = []
        def wait(seconds):
            self.assertGreater(seconds, 0)
            now[0] += seconds
        def http(request, timeout):
            calls.append((now[0], request.full_url))
            if len(calls) == 1:
                raise HTTPError("fake", 429, "", {}, io.BytesIO(b"PerDay"))
            if len(calls) == 2:
                raise TimeoutError()
            if len(calls) == 11:
                raise KeyboardInterrupt()
            schema = json.loads(request.data)["generationConfig"]["responseJsonSchema"]
            if "matches" in schema["properties"]:
                output = dict(status="out_of_scope", matches=[], facts=[], uncertain_facts=[])
            else:
                output = dict(status="no_data", penalty=None, citations=[], missing=[], answer="test")
            part = {"text": json.dumps(output)}
            data = {"candidates": [{"finishReason": "STOP", "content": {"parts": [part]}}]}
            return io.BytesIO(json.dumps(data).encode())

        with TemporaryDirectory() as tmp, patch("llm.urlopen", side_effect=http), patch.object(
            g, "time", side_effect=lambda: now[0]
        ), patch.object(g, "sleep", side_effect=wait), redirect_stdout(io.StringIO()):
            path = Path(tmp) / "test.json"
            doc, dataset = g.prepare(path)
            with self.assertRaises(KeyboardInterrupt):
                g.process(path, doc, dataset, self.args, "fake-private-key")
            doc, dataset = g.prepare(path)
            g.process(path, doc, dataset, self.args, "fake-private-key")
            self.assertNotIn("fake-private-key", path.read_text("utf8"))
            self.assertEqual(len(calls), 247)
            self.assertNotEqual(calls[0][1], calls[1][1])
            self.assertTrue(all(row["state"] == "completed" for row in doc["records"]))
            self.assertEqual(len(doc["records"]), 305)
            g.process(path, doc, dataset, self.args, "fake-private-key")
            self.assertEqual(len(calls), 247)
