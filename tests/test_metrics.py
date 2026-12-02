import unittest
from datetime import date, timedelta

import pathfix  # noqa: F401

from paperdesk.bars import Bar
from paperdesk.metrics import (
    equity_curve,
    max_drawdown,
    net_returns,
    positions_from_signals,
    sharpe,
    signal_series,
)


def _bars(closes: list[float]) -> list[Bar]:
    start = date(2024, 1, 2)
    bars: list[Bar] = []
    previous = closes[0]
    for index, close in enumerate(closes):
        open_ = previous if index else close
        high = max(open_, close)
        low = min(open_, close)
        if high == low:
            high += 0.01
            low = max(0.01, low - 0.01)
        bars.append(
            Bar(
                date=(start + timedelta(days=index)).isoformat(),
                open=open_,
                high=high,
                low=low,
                close=close,
                volume=1_000,
            )
        )
        previous = close
    return bars


class MetricsTests(unittest.TestCase):
    def test_position_lags_the_signal(self):
        self.assertEqual(
            positions_from_signals([None, None, 1.0, 1.0]),
            [0.0, 0.0, 0.0, 1.0],
        )

    def test_same_bar_jump_is_not_captured(self):
        bars = _bars([100, 100, 200, 200])
        pnl = net_returns(bars, [None, None, 1.0, 1.0], cost_bps=0)
        self.assertEqual(pnl[2], 0.0)
        self.assertEqual(pnl[3], 0.0)

    def test_signal_series_only_receives_the_prefix(self):
        bars = _bars([10, 11, 12, 13])
        seen: list[int] = []

        def spy(prefix):
            seen.append(len(prefix))
            return 0.0

        self.assertEqual(signal_series(bars, spy), [0.0, 0.0, 0.0, 0.0])
        self.assertEqual(seen, [1, 2, 3, 4])

    def test_drawdown_and_flat_sharpe(self):
        self.assertAlmostEqual(max_drawdown([1.0, 1.1, 0.99]), (1.1 - 0.99) / 1.1)
        self.assertEqual(sharpe([0.0, 0.0, 0.0]), 0.0)
        self.assertAlmostEqual(equity_curve([0.1, -0.1], start=1.0)[-1], 0.99)

    def test_turnover_cost_is_charged_when_the_position_changes(self):
        bars = _bars([100, 100, 100])
        pnl = net_returns(bars, [1.0, 1.0, 1.0], cost_bps=100)
        # Position becomes long on the second bar, so that bar pays 1% once.
        self.assertAlmostEqual(pnl[0], 0.0)
        self.assertAlmostEqual(pnl[1], -0.01)
        self.assertAlmostEqual(pnl[2], 0.0)


if __name__ == "__main__":
    unittest.main()
