import unittest

import pathfix  # noqa: F401

from paperdesk.allocate import Target
from paperdesk.broker import PaperBroker
from paperdesk.errors import ConfigError


class BrokerTests(unittest.TestCase):
    def test_live_broker_cannot_be_built(self):
        with self.assertRaises(ConfigError):
            PaperBroker(cash=1_000, mode="live")

    def test_buy_slippage_is_worse_and_sell_slippage_is_worse(self):
        broker = PaperBroker(cash=10_000)
        broker.rebalance([Target("ALFA", "sma_cross", 0.5)], {"ALFA": 100}, 100, "2024-01-03")
        buy = broker.fills[0]
        self.assertEqual(buy.side, "buy")
        self.assertGreater(buy.price, 100)
        held = broker.positions["ALFA"]
        broker.rebalance([], {"ALFA": 100}, 100, "2024-01-04")
        sell = broker.fills[-1]
        self.assertEqual(sell.side, "sell")
        self.assertLess(sell.price, 100)
        self.assertNotIn("ALFA", broker.positions)
        self.assertGreater(held, 0)
        self.assertGreater(broker.cash, 0)

    def test_full_weight_leaves_cash_when_risk_cap_is_respected(self):
        broker = PaperBroker(cash=10_000)
        broker.rebalance([Target("ALFA", "sma_cross", 0.98)], {"ALFA": 50}, 0, "2024-01-03")
        self.assertGreater(broker.cash, 0)
        equity = broker.equity({"ALFA": 50})
        weight = broker.positions["ALFA"] * 50 / equity
        self.assertAlmostEqual(weight, 0.98, places=6)


if __name__ == "__main__":
    unittest.main()
