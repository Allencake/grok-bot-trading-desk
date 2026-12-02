import unittest
from dataclasses import replace
from datetime import date, timedelta

import pathfix  # noqa: F401

from paperdesk.bars import Bar, demo_books
from paperdesk.briefing import render_briefing
from paperdesk.config import load_settings
from paperdesk.cycle import run_demo, run_step
from paperdesk.screen import ScreenRules, holdout_start
from paperdesk.strategies import Strategy


def _flat(n: int) -> list[Bar]:
    """A quiet but non-zero series so inverse-vol sizing has a denominator."""

    start = date(2024, 1, 2)
    bars: list[Bar] = []
    previous = 100.0
    for index in range(n):
        close = 100.0 + ((index % 5) - 2) * 0.4
        open_ = previous
        bars.append(
            Bar(
                date=(start + timedelta(days=index)).isoformat(),
                open=open_,
                high=max(open_, close) + 0.05,
                low=max(0.05, min(open_, close) - 0.05),
                close=close,
                volume=1_000,
            )
        )
        previous = close
    return bars


def _always(bars):
    return 1.0 if bars else None


class CycleTests(unittest.TestCase):
    def test_holdout_does_not_change_admissions(self):
        bars = _flat(90)
        books = {"ALFA": bars}
        rules = ScreenRules(
            min_trades=0,
            min_check_sharpe=-100,
            max_check_drawdown=0.99,
            min_check_bars=5,
            shortlist=1,
        )
        settings = replace(
            load_settings(env={}),
            max_drawdown_pct=0.99,
            max_daily_loss_pct=0.99,
            slippage_bps=0,
        )
        strategy = Strategy("always_long", "始终看多", "Always long", _always)
        first = run_demo(books, settings, rules=rules, strategies=(strategy,), data_label="sample")
        self.assertEqual(first.admissions, {"ALFA": "always_long"})
        cut = holdout_start(len(bars), rules.holdout_ratio)
        crashed = []
        previous = bars[0].close
        for index, bar in enumerate(bars):
            if index < cut:
                crashed.append(bar)
                previous = bar.close
                continue
            # Keep the entry open, then mark a much lower close. Scaling both
            # open and close would leave returns unchanged and hide leakage.
            open_ = previous
            close = max(1.0, bar.close * 0.4)
            crashed.append(
                Bar(
                    bar.date,
                    open_,
                    max(open_, close) + 0.05,
                    max(0.05, min(open_, close) - 0.05),
                    close,
                    bar.volume,
                )
            )
            previous = close
        second = run_demo(
            {"ALFA": crashed},
            settings,
            rules=rules,
            strategies=(strategy,),
            data_label="sample",
        )
        self.assertEqual(first.admissions, second.admissions)
        self.assertLess(second.ending_equity, first.ending_equity - 1_000)

    def test_drawdown_halt_flattens(self):
        bars = _flat(90)
        # Leave the sample untouched and gap the holdout down from open to close.
        cut = holdout_start(len(bars))
        crashed = list(bars)
        bar = crashed[cut]
        close = bar.open * 0.8
        crashed[cut] = Bar(bar.date, bar.open, bar.open, close, close, bar.volume)
        rules = ScreenRules(
            min_trades=0,
            min_check_sharpe=-100,
            max_check_drawdown=0.99,
            min_check_bars=5,
            shortlist=1,
        )
        settings = replace(
            load_settings(env={}),
            max_drawdown_pct=0.04,
            max_daily_loss_pct=0.99,
            max_symbol_weight=0.5,
        )
        result = run_demo(
            {"ALFA": crashed},
            settings,
            rules=rules,
            strategies=(Strategy("always_long", "始终看多", "Always long", _always),),
            data_label="sample",
        )
        self.assertTrue(result.halted)
        self.assertEqual(result.ending_weights, {})
        self.assertTrue(any(fill.side == "sell" for fill in result.fills))
        self.assertTrue(any(note.code == "max_drawdown" for note in result.halt_notes))

    def test_kill_switch_never_buys(self):
        settings = replace(load_settings(env={}), kill_switch=True)
        rules = ScreenRules(min_trades=0, min_check_sharpe=-100, max_check_drawdown=0.99, min_check_bars=5)
        result = run_demo(
            {"ALFA": _flat(90)},
            settings,
            rules=rules,
            strategies=(Strategy("always_long", "始终看多", "Always long", _always),),
        )
        self.assertTrue(result.halted)
        self.assertEqual(result.fills, [])
        self.assertAlmostEqual(result.ending_equity, settings.starting_cash)

    def test_step_is_idempotent_and_hides_the_fill_bar(self):
        books = demo_books()
        seen: list[str] = []

        def spy(prefix):
            seen.append(prefix[-1].date)
            return 0.0

        settings = load_settings(env={})
        strategy = Strategy("spy", "钩子", "Spy", spy)
        first, ledger = run_step(
            books,
            settings,
            None,
            strategies=(strategy,),
            data_label="demo",
        )
        last = books["ALFA"][-1].date
        self.assertNotIn(last, seen)
        self.assertTrue(seen)
        self.assertFalse(first.unchanged)
        self.assertEqual(ledger["mode"], "paper")
        second, again = run_step(books, settings, ledger, strategies=(strategy,), data_label="demo")
        self.assertTrue(second.unchanged)
        self.assertEqual(again["fills"], ledger["fills"])
        self.assertEqual(again["last_processed_date"], last)

    def test_briefing_labels_demo_numbers(self):
        result = run_demo(demo_books(), load_settings(env={}), data_label="demo")
        accepted = [item for item in result.screens if item.accepted]
        rejected = [item for item in result.screens if not item.accepted]
        self.assertTrue(accepted)
        self.assertTrue(rejected)
        text = render_briefing(result)
        self.assertIn("mode: paper", text)
        self.assertIn("data: demo", text)
        self.assertIn("演示", text)
        self.assertIn("不是作者的实盘记录", text)
        self.assertIn("not a live track record", text)
        self.assertIn("没有参与筛选", text)


if __name__ == "__main__":
    unittest.main()
