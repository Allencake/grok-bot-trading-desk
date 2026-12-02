import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest import mock

import pathfix  # noqa: F401

from paperdesk.bars import demo_books, load_dir, write_demo
from paperdesk.cli import main
from paperdesk.config import load_settings
from paperdesk.schedule import TASKS, briefing_slot, due_report, fresh_state, stamp


ROOT = Path(__file__).resolve().parents[1]


class ScheduleTests(unittest.TestCase):
    def test_roster_and_two_briefing_slots(self):
        now = datetime(2026, 12, 2, 8, 0)
        report = due_report(fresh_state(), now)
        self.assertEqual(report["due"], list(TASKS))
        self.assertTrue(report["briefing_due"])
        self.assertEqual(report["briefing_slot"], "2026-12-02T08")
        stamped = stamp(fresh_state(), report, now)
        ten_later = due_report(stamped, datetime(2026, 12, 2, 8, 10))
        self.assertNotIn("execute", ten_later["due"])
        self.assertNotIn("scout", ten_later["due"])
        self.assertFalse(ten_later["briefing_due"])
        sixteen = due_report(stamped, datetime(2026, 12, 2, 8, 16))
        self.assertIn("execute", sixteen["due"])
        self.assertIn("portfolio", sixteen["due"])
        self.assertIn("risk", sixteen["due"])
        self.assertNotIn("scout", sixteen["due"])
        self.assertNotIn("validate", sixteen["due"])
        evening = due_report(stamped, datetime(2026, 12, 2, 20, 5))
        self.assertTrue(evening["briefing_due"])
        self.assertEqual(evening["briefing_slot"], "2026-12-02T20")
        self.assertEqual(briefing_slot(datetime(2026, 12, 2, 7, 0)), "2026-12-01T20")


class CliTests(unittest.TestCase):
    def test_env_example_is_paper_and_has_no_secrets(self):
        example = ROOT / ".env.example"
        text = example.read_text(encoding="utf-8").lower()
        for banned in ("api_key", "api-secret", "secret", "wallet", "binance", "private_key"):
            self.assertNotIn(banned, text)
        settings = load_settings(env={}, dotenv=example)
        self.assertEqual(settings.mode, "paper")
        self.assertFalse(settings.kill_switch)
        self.assertFalse(settings.allow_short)

    def test_source_does_not_import_a_network_stack(self):
        for path in (ROOT / "src" / "paperdesk").glob("*.py"):
            source = path.read_text(encoding="utf-8").lower()
            for banned in ("urllib", "requests", "http.client", "socket", "ccxt", "binance"):
                self.assertNotIn(banned, source, path.name)

    def test_demo_step_tick_and_live_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "demo"
            write_demo(data)
            books = load_dir(data)
            self.assertEqual(set(books), {"ALFA", "BRAVO", "CHARLIE", "DELTA"})
            out = root / "out"
            with redirect_stdout(io.StringIO()):
                code = main(
                    ["--env-file", str(ROOT / ".env.example"), "demo", "--data", str(data), "--out", str(out)]
                )
            self.assertEqual(code, 0)
            briefing = (out / "briefing.md").read_text(encoding="utf-8")
            self.assertIn("mode: paper", briefing)
            self.assertIn("演示", briefing)
            payload = json.loads((out / "cycle.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["mode"], "paper")
            self.assertFalse(payload["live_orders"] if "live_orders" in payload else False)

            ledger = root / "ledger.json"
            with redirect_stdout(io.StringIO()):
                step_code = main(
                    [
                        "--env-file",
                        str(ROOT / ".env.example"),
                        "step",
                        "--data",
                        str(data),
                        "--ledger",
                        str(ledger),
                        "--out",
                        str(out),
                    ]
                )
            self.assertEqual(step_code, 0)
            with redirect_stdout(io.StringIO()):
                again = main(
                    [
                        "--env-file",
                        str(ROOT / ".env.example"),
                        "step",
                        "--data",
                        str(data),
                        "--ledger",
                        str(ledger),
                        "--out",
                        str(out),
                    ]
                )
            self.assertEqual(again, 0)
            step_text = (out / "step.md").read_text(encoding="utf-8")
            self.assertIn("没有新的 K 线", step_text)

            state = root / "roster.json"
            with redirect_stdout(io.StringIO()):
                tick = main(
                    [
                        "--env-file",
                        str(ROOT / ".env.example"),
                        "tick",
                        "--state",
                        str(state),
                        "--now",
                        "2026-12-02T08:00:00",
                        "--commit",
                    ]
                )
            self.assertEqual(tick, 0)
            saved = json.loads(state.read_text(encoding="utf-8"))
            self.assertEqual(saved["mode"], "paper")
            self.assertEqual(saved["last_briefing_slot"], "2026-12-02T08")

            with redirect_stdout(io.StringIO()):
                limits = main(["--env-file", str(ROOT / ".env.example"), "limits"])
            self.assertEqual(limits, 0)

        with mock.patch.dict(os.environ, {"TRADING_MODE": "live"}):
            self.assertEqual(main(["limits"]), 2)

    def test_demo_books_are_deterministic(self):
        self.assertEqual(demo_books()["ALFA"][0].date, demo_books()["ALFA"][0].date)
        self.assertGreater(len(demo_books()["ALFA"]), 120)
        loaded = load_dir(ROOT / "data" / "demo")
        fresh = demo_books()
        self.assertEqual(set(loaded), set(fresh))
        for symbol in fresh:
            self.assertEqual(loaded[symbol], fresh[symbol])
        about = (ROOT / "data" / "demo" / "ABOUT.txt").read_text(encoding="utf-8")
        self.assertIn("演示", about)
        self.assertIn("demo", about)


if __name__ == "__main__":
    unittest.main()
