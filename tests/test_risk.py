import unittest
from dataclasses import replace

import pathfix  # noqa: F401

from paperdesk.allocate import Target, cap_weights
from paperdesk.config import load_settings
from paperdesk.errors import ConfigError
from paperdesk.risk import breach_reason, review_targets


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.settings = load_settings(env={})

    def test_live_mode_is_rejected(self):
        with self.assertRaises(ConfigError):
            load_settings(env={"TRADING_MODE": "live"})

    def test_kill_switch_flattens(self):
        settings = replace(self.settings, kill_switch=True)
        decision = review_targets([Target("ALFA", "sma_cross", 0.2)], settings)
        self.assertTrue(decision.halt)
        self.assertEqual(decision.targets, ())
        self.assertEqual(decision.notes[0].code, "kill_switch")

    def test_name_cap_and_short_block(self):
        clipped = review_targets([Target("ALFA", "sma_cross", 0.9)], self.settings)
        self.assertAlmostEqual(clipped.targets[0].weight, 0.25)
        blocked = review_targets([Target("ALFA", "sma_cross", -0.2)], self.settings)
        self.assertEqual(blocked.targets, ())
        self.assertEqual(blocked.notes[0].code, "short_blocked")

    def test_gross_cap_and_weight_math(self):
        decision = review_targets(
            [Target("ALFA", "sma_cross", 0.6), Target("BRAVO", "sma_cross", 0.6)],
            self.settings,
        )
        gross = sum(abs(item.weight) for item in decision.targets)
        self.assertLessEqual(gross, self.settings.deployable_gross + 1e-9)
        self.assertTrue(all(abs(item.weight) <= 0.25 + 1e-9 for item in decision.targets))
        two = cap_weights([1, 1], cap=0.25, gross=0.98)
        self.assertAlmostEqual(sum(two), 0.5)
        four = cap_weights([1, 1, 1, 1], cap=0.25, gross=0.98)
        self.assertAlmostEqual(sum(four), 0.98)
        self.assertTrue(all(weight <= 0.25 + 1e-9 for weight in four))

    def test_account_breaches(self):
        drawdown = breach_reason(80, 100, 100, self.settings)
        self.assertIsNotNone(drawdown)
        assert drawdown is not None
        self.assertEqual(drawdown.code, "max_drawdown")
        daily = breach_reason(96, 100, 100, replace(self.settings, max_drawdown_pct=0.5))
        self.assertIsNotNone(daily)
        assert daily is not None
        self.assertEqual(daily.code, "daily_loss")
        self.assertIsNone(breach_reason(99, 100, 100, self.settings))


if __name__ == "__main__":
    unittest.main()
